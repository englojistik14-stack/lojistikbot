"""Project / shot-list model shared by every agent.

All hand-offs between agents go through two JSON files inside
projects/<slug>/:

  project.json  - brief, delivery format, backend, look & sound bible
  shots.json    - ordered shot list; each agent fills its own fields

This keeps the pipeline resumable: any step can be re-run, and a shot that
already passed QC is never regenerated.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

from . import config

SHOT_STATUSES = ("planned", "prompted", "encoded", "generated", "qc_pass", "qc_fail", "failed_final")


@dataclass
class Shot:
    id: str
    duration_s: float
    purpose: str = ""                 # Creative Director: why this shot exists
    action: str = ""                  # Screenwriter: what happens
    camera: str = ""                  # Cinematographer: move, lens, framing
    lighting: str = ""                # Cinematographer
    subject_refs: list[str] = field(default_factory=list)   # characters/ or products/ ids
    prompt: str = ""                  # AI Video Engineer: final model prompt
    negative: str = config.DEFAULT_NEGATIVE
    seed: int = 0
    steps: int | None = None
    guidance: float | None = None
    num_frames: int | None = None
    speed: float = 1.0                # Film Editor: <1 = slow motion retime
    transition_in: str = "cut"        # cut | dissolve | fade_black
    sound_cues: list[str] = field(default_factory=list)
    status: str = "planned"
    attempts: int = 0
    qc: dict[str, Any] = field(default_factory=dict)
    takes: list[str] = field(default_factory=list)
    selected_take: str = ""


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
    return s[:48] or "project"


class Project:
    def __init__(self, slug: str):
        self.slug = slug
        self.dir = config.PROJECTS / slug
        self.meta_path = self.dir / "project.json"
        self.shots_path = self.dir / "shots.json"

    # ---- folders -------------------------------------------------------
    @property
    def embeds_dir(self) -> Path: return self._d("embeds")
    @property
    def clips_dir(self) -> Path: return self._d("clips")
    @property
    def qc_dir(self) -> Path: return self._d("qc")
    @property
    def audio_dir(self) -> Path: return self._d("audio")
    @property
    def edit_dir(self) -> Path: return self._d("edit")
    @property
    def render_dir(self) -> Path:
        p = config.RENDERS / self.slug
        p.mkdir(parents=True, exist_ok=True)
        return p

    def _d(self, name: str) -> Path:
        p = self.dir / name
        p.mkdir(parents=True, exist_ok=True)
        return p

    # ---- io --------------------------------------------------------------
    def exists(self) -> bool:
        return self.meta_path.exists()

    def load_meta(self) -> dict:
        return json.loads(self.meta_path.read_text())

    def save_meta(self, meta: dict) -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        self.meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False))

    def load_shots(self) -> list[Shot]:
        if not self.shots_path.exists():
            return []
        raw = json.loads(self.shots_path.read_text())
        known = Shot.__dataclass_fields__.keys()
        return [Shot(**{k: v for k, v in s.items() if k in known}) for s in raw]

    def save_shots(self, shots: list[Shot]) -> None:
        self.shots_path.write_text(json.dumps([asdict(s) for s in shots], indent=2, ensure_ascii=False))

    def update_shot(self, shot: Shot) -> None:
        shots = self.load_shots()
        shots = [shot if s.id == shot.id else s for s in shots]
        self.save_shots(shots)


def new_project(title: str, brief: str, fmt: str = "fhd", fps: int = 24, duration: int = 15,
                backend: str = "wan21_t2v_1.3b", codec: str = "h264") -> Project:
    if fmt not in config.FORMATS:
        raise ValueError(f"format must be one of {list(config.FORMATS)}")
    if fps not in config.FPS_CHOICES:
        raise ValueError(f"fps must be one of {config.FPS_CHOICES}")
    proj = Project(slugify(title))
    meta = {
        "title": title,
        "brief": brief,
        "format": fmt,
        "fps": fps,
        "duration_s": duration,
        "backend": backend,
        "codec": codec,
        "look": {"grade": "neutral_premium", "grain": 0.0, "vignette": 0.0},
        "sound": {"music": "procedural", "vo": None, "lufs": -14},
        "endcard": {"brand": "", "tagline": "", "product_line": ""},
    }
    proj.save_meta(meta)
    if not proj.shots_path.exists():
        proj.save_shots([])
    return proj


def native_frames(duration_s: float, speed: float, native_fps: int) -> int:
    """Frames the model must render so that, after retiming by `speed`, the
    clip lasts `duration_s`. Snapped to Wan's 4k+1 rule, capped at 81."""
    import math
    needed = duration_s * speed * native_fps + 1   # +1: never run short after retime
    k = max(4, math.ceil((needed - 1) / 4))
    return min(81, 4 * k + 1)
