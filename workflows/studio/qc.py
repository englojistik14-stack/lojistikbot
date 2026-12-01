"""Automatic quality control (Quality Inspector, stage 1).

Objective metrics are computed per take; a contact sheet is written so the
Quality Inspector agent (Claude, multimodal) can do the visual review of
hands / faces / product shape / realism that pixel statistics cannot judge.
The visual verdict is merged with `merge_visual_review`.
"""
from __future__ import annotations

import json
from pathlib import Path

import cv2
import numpy as np

from . import config


def load_frames(path: Path) -> np.ndarray:
    npy = path.with_suffix(".npy")
    if npy.exists():
        return np.load(npy)
    cap = cv2.VideoCapture(str(path))
    out = []
    while True:
        ok, f = cap.read()
        if not ok:
            break
        out.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    return np.stack(out)


def metrics(frames: np.ndarray) -> dict:
    gray = np.stack([cv2.cvtColor(f, cv2.COLOR_RGB2GRAY) for f in frames]).astype(np.float32)
    sharp = [cv2.Laplacian(g, cv2.CV_32F).var() for g in gray[:: max(1, len(gray) // 12)]]
    luma = gray.mean(axis=(1, 2))
    flicker = float(np.abs(np.diff(luma)).mean()) if len(luma) > 1 else 0.0
    # temporal second derivative isolates flicker from smooth exposure ramps
    jitter = float(np.abs(np.diff(luma, 2)).mean()) if len(luma) > 2 else 0.0

    warp_err, frozen = [], 0
    for a, b in zip(gray[:-1], gray[1:]):
        d = np.abs(a - b).mean()
        if d < 0.35:
            frozen += 1
        flow = cv2.calcOpticalFlowFarneback(b.astype(np.uint8), a.astype(np.uint8), None,
                                            0.5, 3, 15, 3, 5, 1.2, 0)
        h, w = a.shape
        gx, gy = np.meshgrid(np.arange(w), np.arange(h))
        warped = cv2.remap(a, (gx + flow[..., 0]).astype(np.float32),
                           (gy + flow[..., 1]).astype(np.float32), cv2.INTER_LINEAR)
        warp_err.append(float(np.abs(warped - b)[8:-8, 8:-8].mean()))
    motion = float(np.mean([np.abs(a - b).mean() for a, b in zip(gray[:-1], gray[1:])])) if len(gray) > 1 else 0

    clip_hi = float((gray > 250).mean())
    clip_lo = float((gray < 3).mean())

    def hist(f):
        h = cv2.calcHist([f], [0, 1, 2], None, [8, 8, 8], [0, 256] * 3)
        return cv2.normalize(h, h).flatten()
    drift = float(cv2.compareHist(hist(frames[0]), hist(frames[-1]), cv2.HISTCMP_BHATTACHARYYA))

    return {
        "frames": int(len(frames)),
        "sharpness": round(float(np.median(sharp)), 2),
        "flicker": round(flicker, 3),
        "jitter": round(jitter, 3),
        "warp_error": round(float(np.mean(warp_err)) if warp_err else 0.0, 3),
        "motion": round(motion, 3),
        "frozen_ratio": round(frozen / max(1, len(gray) - 1), 3),
        "clipped_highlights": round(clip_hi, 4),
        "crushed_shadows": round(clip_lo, 4),
        "color_drift": round(drift, 3),
    }


def auto_verdict(m: dict) -> tuple[bool, list[str]]:
    L = config.QC_LIMITS
    issues = []
    if m["sharpness"] < L["min_sharpness"]:
        issues.append(f"soft image (sharpness {m['sharpness']} < {L['min_sharpness']})")
    if m["jitter"] > L["max_flicker"] / 2:
        issues.append(f"luminance flicker (jitter {m['jitter']})")
    if m["warp_error"] > L["max_warp_error"]:
        issues.append(f"temporal instability / morphing (warp {m['warp_error']})")
    if m["frozen_ratio"] > L["max_frozen_ratio"]:
        issues.append(f"frozen / static frames ({m['frozen_ratio']:.0%})")
    if m["clipped_highlights"] > 0.08:
        issues.append(f"blown highlights ({m['clipped_highlights']:.1%})")
    if m["color_drift"] > 0.45:
        issues.append(f"strong colour/scene drift first->last ({m['color_drift']})")
    return (not issues), issues


def contact_sheet(frames: np.ndarray, out: Path, cols: int = 3, rows: int = 2, label: str = "") -> Path:
    n = cols * rows
    idx = np.linspace(0, len(frames) - 1, n).astype(int)
    tiles = []
    for i in idx:
        f = cv2.cvtColor(frames[i], cv2.COLOR_RGB2BGR).copy()
        cv2.putText(f, f"{label} f{i}", (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 1, cv2.LINE_AA)
        tiles.append(f)
    grid = np.vstack([np.hstack(tiles[r * cols:(r + 1) * cols]) for r in range(rows)])
    out.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out), grid, [cv2.IMWRITE_JPEG_QUALITY, 88])
    return out


def inspect(clip: Path, qc_dir: Path, label: str) -> dict:
    frames = load_frames(clip)
    m = metrics(frames)
    ok, issues = auto_verdict(m)
    sheet = contact_sheet(frames, qc_dir / f"{clip.stem}_sheet.jpg", label=label)
    rep = {"clip": str(clip), "metrics": m, "auto_pass": ok, "auto_issues": issues,
           "contact_sheet": str(sheet), "visual_review": None}
    (qc_dir / f"{clip.stem}_qc.json").write_text(json.dumps(rep, indent=2))
    return rep


def merge_visual_review(qc_json: Path, scores: dict, notes: str) -> dict:
    """scores: realism, anatomy, motion, product_fidelity, lighting, cinematic (0-10)."""
    rep = json.loads(qc_json.read_text())
    overall = round(sum(scores.values()) / len(scores), 2)
    hard_fail = any(v < 5 for v in scores.values())
    rep["visual_review"] = {"scores": scores, "overall": overall, "notes": notes}
    rep["final_pass"] = bool(rep["auto_pass"] and not hard_fail
                             and overall >= config.QC_LIMITS["min_overall_score"])
    qc_json.write_text(json.dumps(rep, indent=2))
    return rep
