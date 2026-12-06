"""QUALITY CONTROL AGENT.

Scores each scene on the 100-point rubric. Automatic scoring is heuristic and NOT definitive:
- pixel metrics (sharpness, exposure, motion, black/frozen frames, resolution) are measured;
- semantic checks (wheels, axles, anatomy, garbled text, logos) need a local vision model (Ollama);
  without it those items are marked `unverified` and the score is capped accordingly.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
from PIL import Image

from .. import llm
from ..config import load_settings
from ..post import ff

RUBRIC = {"photorealism": 25, "motion_physics": 20, "consistency": 15, "camera_composition": 10,
          "message_fit": 10, "technical": 10, "brand_accuracy": 10}


def _gray(p: Path, w: int = 480) -> np.ndarray:
    im = Image.open(p).convert("L")
    im = im.resize((w, int(im.height * w / im.width)))
    return np.asarray(im, dtype=np.float32)


def _sharpness(g: np.ndarray) -> float:
    lap = -4 * g[1:-1, 1:-1] + g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]
    return float(lap.var())


def pixel_metrics(video: Path, frames_dir: Path) -> dict:
    frames = ff.extract_frames(video, frames_dir, count=4, prefix=video.stem)
    if not frames:
        return {"error": "kare çıkarılamadı"}
    grays = [_gray(f) for f in frames]
    diffs = [float(np.abs(grays[i] - grays[i - 1]).mean()) for i in range(1, len(grays))]
    err = ff.run_stderr(["-i", video, "-vf", "blackdetect=d=0.3:pix_th=0.08,freezedetect=n=0.003:d=1.0",
                         "-an", "-f", "null", "-"])
    info = ff.probe(video)
    rgb = np.asarray(Image.open(frames[len(frames) // 2]).convert("RGB").resize((160, 90)), dtype=np.float32)
    return {
        "frames": [str(f) for f in frames],
        "sharpness": round(float(np.mean([_sharpness(g) for g in grays])), 1),
        "brightness": round(float(np.mean([g.mean() for g in grays])), 1),
        "contrast": round(float(np.mean([g.std() for g in grays])), 1),
        "motion": round(float(np.mean(diffs)) if diffs else 0.0, 2),
        "black_segments": len(re.findall(r"black_start", err)),
        "frozen_segments": len(re.findall(r"freeze_start", err)),
        "width": info.get("width", 0), "height": info.get("height", 0), "duration": info.get("duration", 0),
        "mean_rgb": [round(float(x), 1) for x in rgb.reshape(-1, 3).mean(0)],
    }


VISION_PROMPT = (
    "You are a strict quality inspector for a photorealistic logistics advertisement. Intended shot: {desc}\n"
    "Inspect the image and answer ONLY JSON: {{\"photorealism\":0-10, \"matches_description\":0-10, "
    "\"physics_ok\":true/false, \"wheel_axle_or_vehicle_errors\":true/false, \"anatomy_errors\":true/false, "
    "\"garbled_text\":true/false, \"visible_third_party_logos\":true/false, \"issues\":[short strings]}}")


def vision_check(frames: list[str], desc: str) -> dict | None:
    s = load_settings()
    if not llm.available(s.ollama_vision_model):
        return None
    res = llm.generate_json(VISION_PROMPT.format(desc=desc[:600]), model=s.ollama_vision_model,
                            images=[Path(frames[len(frames) // 2])], timeout=300)
    return res if isinstance(res, dict) else None


def score_scene(asset: dict, scene: dict, frames_dir: Path) -> dict:
    m = pixel_metrics(Path(asset["path"]), frames_dir)
    st = asset["source_type"]
    notes, unverified = [], []
    if "error" in m:
        return {"total": 0, "breakdown": {}, "metrics": m, "notes": ["analiz başarısız"], "pass": False}
    v = None if st == "placeholder" else vision_check(m["frames"], scene["image_prompt"])
    s = {}
    if st == "placeholder":
        s = {k: 0 for k in RUBRIC}
        notes.append("Yer tutucu taslak kart - gerçek görüntü yok")
    else:
        real = st in ("real_stock", "user_footage")
        # photorealism
        if v:
            s["photorealism"] = round(25 * min(10, float(v.get("photorealism", 0))) / 10)
        else:
            s["photorealism"] = 22 if real else (12 if st == "ai_video" else 10)
            if not real:
                unverified.append("fotogerçekçilik (görsel model yok)")
        # motion & physics
        if st == "ai_image_animated":
            mp = 6
            notes.append("Durağan görsel + sanal kamera hareketi (gerçek hareket değil)")
        elif real:
            mp = 18 if m["motion"] > 0.4 else 12
        else:
            mp = 10
            unverified.append("hareket/fizik doğruluğu")
        if v:
            if not v.get("physics_ok", True) or v.get("wheel_axle_or_vehicle_errors") or v.get("anatomy_errors"):
                mp = min(mp, 6)
                notes.append("Görsel model fizik/araç/anatomi hatası bildirdi")
            elif not real:
                mp = 16
        mp -= 8 if m["frozen_segments"] and st != "ai_image_animated" else 0
        s["motion_physics"] = max(0, mp)
        # consistency (refined later against the project median)
        s["consistency"] = 12
        # camera & composition
        s["camera_composition"] = 10 if m["sharpness"] > 120 else (8 if m["sharpness"] > 40 else 5)
        if m["brightness"] < 25 or m["brightness"] > 235:
            s["camera_composition"] -= 2
            notes.append("Pozlama aşırı karanlık/parlak")
        # message fit
        s["message_fit"] = round(10 * float(v.get("matches_description", 7)) / 10) if v else 7
        if not v:
            unverified.append("içerik-mesaj uyumu (anahtar kelime eşleşmesi)")
        # technical
        h = min(m["width"], m["height"] * 16 / 9) if m["height"] else 0
        s["technical"] = 10 if h >= 1900 else (7 if h >= 1270 else 4)
        if m["black_segments"]:
            s["technical"] -= 3
            notes.append("Siyah kare bölümü tespit edildi")
        if m["duration"] + 0.05 < scene["duration"] and st != "placeholder":
            s["technical"] -= 3
            notes.append(f"Klip sahneden kısa ({m['duration']:.1f}s < {scene['duration']}s) - döngü/yavaşlatma gerekir")
        # brand accuracy
        b = 10 if st == "user_footage" else 8
        if v and (v.get("garbled_text") or v.get("visible_third_party_logos")):
            b = 4
            notes.append("Bozuk yazı veya üçüncü taraf logosu görünüyor")
        elif real and not v:
            unverified.append("üçüncü taraf logo/marka kontrolü")
        s["brand_accuracy"] = b
        if v and v.get("issues"):
            notes += [f"vision: {x}" for x in v["issues"][:5]]
    total = int(sum(max(0, x) for x in s.values()))
    return {"total": total, "breakdown": s, "metrics": m, "notes": notes, "unverified": unverified,
            "vision_model_used": bool(v), "pass": total >= load_settings().qc_threshold}


def refine_consistency(results: list[dict]) -> None:
    """Penalise scenes whose colour balance is far from the film's median look."""
    cols = [r["qc"]["metrics"].get("mean_rgb") for r in results if r["qc"]["metrics"].get("mean_rgb")]
    if len(cols) < 3:
        return
    med = np.median(np.array(cols), axis=0)
    for r in results:
        q = r["qc"]
        c = q["metrics"].get("mean_rgb")
        if not c or r["asset"]["source_type"] == "placeholder":
            continue
        dist = float(np.linalg.norm(np.array(c) - med))
        q["breakdown"]["consistency"] = 15 if dist < 25 else (12 if dist < 50 else 8)
        q["total"] = int(sum(max(0, x) for x in q["breakdown"].values()))
        q["pass"] = q["total"] >= load_settings().qc_threshold
        q["metrics"]["color_distance_from_median"] = round(dist, 1)


def final_check(path: Path, expected_dur: float, max_mb: float = 200) -> dict:
    info = ff.probe(path)
    err = ff.run_stderr(["-i", path, "-af", "ebur128=framelog=quiet", "-vn", "-f", "null", "-"])
    lufs = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    checks = {
        "h264": info.get("vcodec") == "h264",
        "aac": info.get("acodec") == "aac",
        "fps_25_or_30": info.get("fps") in (25.0, 30.0, 29.97),
        "duration_30_60": 30 <= info["duration"] <= 61,
        "duration_matches_plan": abs(info["duration"] - expected_dur) < 1.5,
        "size_ok": info["size_bytes"] / 1e6 < max_mb,
        "short_side_1080": min(info.get("width", 0), info.get("height", 0)) >= 1080,
    }
    return {"file": path.name, "info": info, "integrated_lufs": float(lufs[-1]) if lufs else None,
            "checks": checks, "pass": all(checks.values())}
