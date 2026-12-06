"""Paths and user settings. Settings live in <studio>/settings.json (never committed)."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from pathlib import Path

ROOT = Path(os.environ.get("FILMSTUDIO_HOME", Path(__file__).resolve().parent.parent))
PROJECTS_DIR = ROOT / "projects"
MODELS_DIR = ROOT / "models"
VOICES_DIR = MODELS_DIR / "voices"
LIBRARY_DIR = ROOT / "library"
CACHE_DIR = ROOT / "cache"
SETTINGS_FILE = ROOT / "settings.json"
REGISTRY_FILE = ROOT / "TOOL_REGISTRY.json"
WORKFLOWS_DIR = ROOT / "workflows"
ASSETS_DIR = ROOT / "assets"


@dataclass
class Settings:
    # Free API keys (user registers themselves; both services are free)
    pexels_api_key: str = ""
    pixabay_api_key: str = ""
    # Local engines
    comfyui_url: str = "http://127.0.0.1:8188"
    comfyui_video_workflow: str = "wan22_ti2v_5b_api.json"
    comfyui_image_workflow: str = "sdxl_txt2img_api.json"
    ollama_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:7b-instruct"
    ollama_vision_model: str = "qwen2.5vl:7b"
    # Policy
    budget_eur: float = 0.0               # ZERO COST MODE - paid providers are never called
    allow_wikimedia: bool = True
    allow_browser_adapters: bool = False  # only adapters whose ToS was verified by the user
    commercial_use: bool = True           # blocks non-commercial licensed assets/voices
    qc_threshold: int = 80
    max_retries_per_scene: int = 2
    port: int = 8765
    extra: dict = field(default_factory=dict)

    def save(self) -> None:
        SETTINGS_FILE.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")

    def public(self) -> dict:
        d = asdict(self)
        for k in ("pexels_api_key", "pixabay_api_key"):
            d[k] = "••••" + d[k][-4:] if d[k] else ""
        return d


def load_settings() -> Settings:
    s = Settings()
    if SETTINGS_FILE.exists():
        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            for k, v in data.items():
                if hasattr(s, k):
                    setattr(s, k, v)
        except (OSError, json.JSONDecodeError):
            pass
    # Environment overrides
    s.pexels_api_key = os.environ.get("PEXELS_API_KEY", s.pexels_api_key)
    s.pixabay_api_key = os.environ.get("PIXABAY_API_KEY", s.pixabay_api_key)
    return s


def ensure_dirs() -> None:
    for d in (PROJECTS_DIR, VOICES_DIR, LIBRARY_DIR / "music", LIBRARY_DIR / "footage", LIBRARY_DIR / "sfx", CACHE_DIR):
        d.mkdir(parents=True, exist_ok=True)
