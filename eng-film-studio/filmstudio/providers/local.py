"""Local providers: user's own footage library, ComfyUI (Wan2.2 / LTX / SDXL / FLUX-schnell), labelled draft cards."""
from __future__ import annotations

import copy
import json
import random
import time
from pathlib import Path

import requests

from ..config import LIBRARY_DIR, WORKFLOWS_DIR
from ..post import ff
from .base import Provider, ProviderUnavailable, SceneAsset

VIDEO_EXT = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}


class UserLibraryProvider(Provider):
    """Your own footage: drop files into library/footage/. Tags come from the file name or a
    sidecar <name>.json {"tags": [...], "license": "...", "owned_by_brand": true}."""
    key = "user_library"

    def _items(self):
        d = LIBRARY_DIR / "footage"
        for f in sorted(d.glob("**/*")) if d.exists() else []:
            if f.suffix.lower() in VIDEO_EXT:
                side = f.with_suffix(".json")
                meta = json.loads(side.read_text(encoding="utf-8")) if side.exists() else {}
                tags = set(meta.get("tags", [])) | set(f.stem.lower().replace("-", "_").split("_"))
                yield f, {t.lower() for t in tags}, meta

    def available(self):
        return (True, "ok") if any(True for _ in self._items()) else (False, "library/footage boş")

    def fetch(self, scene, out_dir, attempt, exclude):
        words = {w for q in scene["stock_queries"] for w in q.lower().split()} | {scene["id"]}
        ranked = []
        for f, tags, meta in self._items():
            score = len(words & tags)
            if score and f"user:{f.name}" not in exclude:
                ranked.append((score, f, meta))
        ranked.sort(key=lambda x: -x[0])
        if len(ranked) <= attempt:
            raise ProviderUnavailable("Kütüphanede eşleşen çekim yok")
        _, f, meta = ranked[attempt]
        info = ff.probe(f)
        return SceneAsset(path=str(f), provider=self.key, source_type="user_footage",
                          license=meta.get("license", "user-owned footage (user confirmed rights)"),
                          native_width=info.get("width", 0), native_height=info.get("height", 0),
                          asset_id=f"user:{f.name}",
                          notes=["brand-owned" if meta.get("owned_by_brand") else "user library"])


class ComfyUIClient:
    def __init__(self, url: str):
        self.url = url.rstrip("/")

    def alive(self) -> bool:
        try:
            return requests.get(f"{self.url}/system_stats", timeout=2).status_code == 200
        except requests.RequestException:
            return False

    def run(self, workflow: dict, out_dir: Path, timeout: int = 3600) -> list[Path]:
        r = requests.post(f"{self.url}/prompt", json={"prompt": workflow}, timeout=30)
        if r.status_code != 200:
            raise ProviderUnavailable(f"ComfyUI reddetti: {r.text[:300]}")
        pid = r.json()["prompt_id"]
        t0 = time.time()
        while time.time() - t0 < timeout:
            h = requests.get(f"{self.url}/history/{pid}", timeout=30).json()
            if pid in h:
                st = h[pid].get("status", {})
                if st.get("status_str") == "error":
                    raise ProviderUnavailable(f"ComfyUI hata: {json.dumps(st)[:300]}")
                files = []
                for node in h[pid].get("outputs", {}).values():
                    for key in ("videos", "gifs", "images"):
                        for item in node.get(key, []):
                            q = {"filename": item["filename"], "subfolder": item.get("subfolder", ""),
                                 "type": item.get("type", "output")}
                            data = requests.get(f"{self.url}/view", params=q, timeout=120).content
                            p = out_dir / item["filename"]
                            p.write_bytes(data)
                            files.append(p)
                if files:
                    return files
                if st.get("completed"):
                    raise ProviderUnavailable("ComfyUI çıktı üretmedi")
            time.sleep(3)
        raise ProviderUnavailable("ComfyUI zaman aşımı")


def _fill(obj, values: dict):
    if isinstance(obj, dict):
        return {k: _fill(v, values) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_fill(v, values) for v in obj]
    if isinstance(obj, str) and obj.startswith("{{") and obj.endswith("}}"):
        return values.get(obj[2:-2], obj)
    if isinstance(obj, str):
        for k, v in values.items():
            obj = obj.replace("{{" + k + "}}", str(v))
    return obj


class ComfyVideoProvider(Provider):
    """Local text-to-video through ComfyUI (default template: Wan2.2 TI2V-5B, Apache-2.0)."""
    key = "comfyui_video"

    def available(self):
        wf = WORKFLOWS_DIR / self.s.comfyui_video_workflow
        if not wf.exists():
            return False, f"workflow yok: {wf.name}"
        if not ComfyUIClient(self.s.comfyui_url).alive():
            return False, "ComfyUI çalışmıyor (127.0.0.1:8188)"
        return True, "ok"

    def fetch(self, scene, out_dir, attempt, exclude):
        wf_file = WORKFLOWS_DIR / self.s.comfyui_video_workflow
        meta = json.loads(wf_file.read_text(encoding="utf-8"))
        fps = meta.get("_fps", 24)
        length = min(int(meta.get("_max_frames", 121)), int(scene["duration"] * fps) // 4 * 4 + 1)
        values = {"PROMPT": scene["video_prompt"], "NEGATIVE": scene["negative_prompt"],
                  "SEED": random.randint(1, 2**31), "FRAMES": length, "PREFIX": f"engfs_s{scene['n']:02d}"}
        wf = _fill(copy.deepcopy(meta["workflow"]), values)
        files = ComfyUIClient(self.s.comfyui_url).run(wf, out_dir)
        vid = next((f for f in files if f.suffix.lower() in VIDEO_EXT), None)
        if not vid:
            raise ProviderUnavailable("ComfyUI video dosyası döndürmedi")
        info = ff.probe(vid)
        return SceneAsset(path=str(vid), provider=f"comfyui:{meta.get('_model', 'unknown')}", source_type="ai_video",
                          license=meta.get("_license", "see TOOL_REGISTRY.json"),
                          native_width=info.get("width", 0), native_height=info.get("height", 0),
                          asset_id=f"comfy:{vid.name}",
                          notes=[f"AI-generated video, native {info.get('width')}x{info.get('height')} "
                                 f"(upscaled to 1080p in edit - NOT native 1080p)"])


class ComfyImageProvider(Provider):
    """Local text-to-image (SDXL / FLUX-schnell) -> animated still (slow camera move). Labelled as such."""
    key = "comfyui_image"

    def available(self):
        wf = WORKFLOWS_DIR / self.s.comfyui_image_workflow
        if not wf.exists():
            return False, f"workflow yok: {wf.name}"
        if not ComfyUIClient(self.s.comfyui_url).alive():
            return False, "ComfyUI çalışmıyor"
        return True, "ok"

    def fetch(self, scene, out_dir, attempt, exclude):
        meta = json.loads((WORKFLOWS_DIR / self.s.comfyui_image_workflow).read_text(encoding="utf-8"))
        wf = _fill(copy.deepcopy(meta["workflow"]), {"PROMPT": scene["image_prompt"], "NEGATIVE": scene["negative_prompt"],
                                                    "SEED": random.randint(1, 2**31), "PREFIX": f"engfs_i{scene['n']:02d}"})
        files = ComfyUIClient(self.s.comfyui_url).run(wf, out_dir)
        img = next((f for f in files if f.suffix.lower() in {".png", ".jpg", ".webp"}), None)
        if not img:
            raise ProviderUnavailable("ComfyUI görsel döndürmedi")
        dest = out_dir / f"scene_{scene['n']:02d}_kenburns.mp4"
        d = scene["duration"] + 0.5
        frames = int(d * 25)
        ff.run(["-loop", "1", "-i", img, "-t", f"{d:.2f}", "-vf",
                f"scale=3840:-2,zoompan=z='min(zoom+0.0006,1.08)':d={frames}:x='iw/2-(iw/zoom/2)':"
                f"y='ih/2-(ih/zoom/2)':s=1920x1080:fps=25,format=yuv420p", "-c:v", "libx264", "-crf", "18", dest])
        return SceneAsset(path=str(dest), provider=f"comfyui:{meta.get('_model', 'image')}",
                          source_type="ai_image_animated", license=meta.get("_license", "see TOOL_REGISTRY.json"),
                          native_width=1920, native_height=1080, asset_id=f"comfyimg:{img.name}",
                          notes=["AI still image with virtual camera move - NOT generated video motion"])


class PlaceholderProvider(Provider):
    """Last resort: a clearly labelled DRAFT card. Never presented as footage; QC scores it 0."""
    key = "placeholder"

    def available(self):
        return True, "ok"

    def fetch(self, scene, out_dir, attempt, exclude):
        from ..post.graphics import draft_card
        png = out_dir / f"scene_{scene['n']:02d}_draft.png"
        draft_card(png, scene)
        dest = out_dir / f"scene_{scene['n']:02d}_draft.mp4"
        d = scene["duration"] + 0.5
        ff.run(["-loop", "1", "-i", png, "-t", f"{d:.2f}", "-vf",
                f"zoompan=z='1+0.02*on/{int(d*25)}':d={int(d*25)}:s=1920x1080:fps=25,format=yuv420p",
                "-c:v", "libx264", "-crf", "20", dest])
        return SceneAsset(path=str(dest), provider=self.key, source_type="placeholder",
                          license="generated by ENG Film Studio (no third-party content)",
                          native_width=1920, native_height=1080, asset_id=f"draft:{scene['n']}",
                          notes=["DRAFT placeholder - no footage source was available"])
