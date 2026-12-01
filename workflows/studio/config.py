"""Central configuration for the AI Cinematic Production Studio.

Every path is resolved relative to the repository root so the studio can be
moved or cloned without edits. Heavy model weights live OUTSIDE git (see
models/README.md) and are located through STUDIO_MODELS_DIR.
"""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / "workflows"
PROJECTS = ROOT / "projects"
RENDERS = ROOT / "renders"
QUALITY_REPORTS = ROOT / "quality_reports"
STORYBOARDS = ROOT / "storyboards"
CHARACTERS = ROOT / "characters"
PRODUCTS = ROOT / "products"
ASSETS = ROOT / "assets"
MODELS_REGISTRY = ROOT / "models" / "registry.json"

# Weights are tens of GB: keep them out of the repository.
MODELS_DIR = Path(os.environ.get("STUDIO_MODELS_DIR", "/home/user/models_cache"))

# ---------------------------------------------------------------------------
# Delivery formats (section 9 of the master brief)
# ---------------------------------------------------------------------------
FORMATS = {
    "fhd": {"width": 1920, "height": 1080, "label": "1920x1080 Full HD"},
    "uhd": {"width": 3840, "height": 2160, "label": "3840x2160 4K UHD"},
    "vertical": {"width": 1080, "height": 1920, "label": "1080x1920 vertical"},
    "square": {"width": 1080, "height": 1080, "label": "1080x1080 square"},
}
FPS_CHOICES = (24, 25, 30)
DURATIONS = (15, 30, 60)
CODECS = {
    "h264": ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
             "-profile:v", "high", "-movflags", "+faststart"],
    "h265": ["-c:v", "libx265", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p",
             "-tag:v", "hvc1", "-movflags", "+faststart"],
}

# ---------------------------------------------------------------------------
# Generation defaults per backend. "native" = what the model really renders;
# everything above that is upscaling and is reported as such.
# ---------------------------------------------------------------------------
BACKENDS = {
    "wan21_t2v_1.3b": {
        "repo": "Wan-AI/Wan2.1-T2V-1.3B-Diffusers",
        "license": "Apache-2.0 (commercial use allowed)",
        "native_fps": 16,
        "native_landscape": (832, 480),
        "native_portrait": (480, 832),
        "flow_shift": 3.0,
        "steps": 30,
        "guidance": 5.0,
        "frame_rule": "4k+1",
    },
    "wan22_ti2v_5b": {
        "repo": "Wan-AI/Wan2.2-TI2V-5B-Diffusers",
        "license": "Apache-2.0 (commercial use allowed)",
        "native_fps": 24,
        "native_landscape": (1280, 704),
        "native_portrait": (704, 1280),
        "flow_shift": 5.0,
        "steps": 40,
        "guidance": 5.0,
        "frame_rule": "4k+1",
    },
}

DEFAULT_NEGATIVE = (
    "cartoon, CGI render, 3d render, illustration, painting, anime, plastic look, "
    "oversaturated, overexposed, blurry, out of focus, low quality, jpeg artifacts, "
    "flicker, jitter, warping, morphing, melting, deformed, distorted bottle, "
    "changing shape, extra objects, text, watermark, logo distortion, subtitles, "
    "bad anatomy, extra fingers, deformed hands, deformed face, static frame, "
    "worst quality, noisy, grainy mess, split screen, collage"
)

QC_LIMITS = {
    "max_attempts_per_shot": 3,      # never loop forever (section 8)
    "min_sharpness": 25.0,           # variance of Laplacian on 480p frames
    "max_flicker": 6.0,              # mean abs luma delta between frames (0-255)
    "max_warp_error": 9.0,           # optical-flow compensated residual (0-255)
    "max_frozen_ratio": 0.35,        # share of near-identical consecutive frames
    "min_overall_score": 6.5,        # /10, combined automatic + visual review
}
