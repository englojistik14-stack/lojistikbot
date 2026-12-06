"""Project folder, persistent state (for resume), structured JSON hand-off between agents."""
from __future__ import annotations

import json
import threading
import time
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path

from .config import PROJECTS_DIR

STAGES = [
    ("hardware", "Donanım analizi"),
    ("research", "Sektör araştırması"),
    ("creative", "Kreatif konsept"),
    ("script", "Senaryo"),
    ("storyboard", "Storyboard ve çekim planı"),
    ("identity", "Görsel kimlik"),
    ("prompts", "Görsel/video promptları"),
    ("footage", "Sahne üretimi / temini"),
    ("scene_qc", "Sahne kalite kontrolü"),
    ("audio", "Seslendirme, müzik, efekt"),
    ("edit", "Montaj ve render (16:9, 4:5, 9:16)"),
    ("final_qc", "Final kalite kontrolü"),
    ("social", "Sosyal medya paketi"),
    ("reports", "Raporlar"),
]


@dataclass
class Brief:
    niche: str = "logistics"
    topic: str = ""
    brand: str = "ENG Logistics"
    audience: str = ""
    language: str = "en"
    duration: int = 45
    style: str = "cinematic"
    platform: str = "linkedin"
    website: str = ""
    tagline: str = ""
    closing_lines: list[str] = field(default_factory=list)
    voice: str = "male"
    budget_eur: float = 0.0
    resolution: str = "1080p"
    fps: int = 25
    logo_path: str = ""
    reference_images: list[str] = field(default_factory=list)
    auto_publish: bool = False

    @classmethod
    def from_dict(cls, d: dict) -> "Brief":
        b = cls()
        for k, v in d.items():
            if hasattr(b, k) and v is not None and v != "":
                setattr(b, k, v)
        b.duration = max(30, min(60, int(b.duration)))
        b.fps = 30 if int(b.fps) == 30 else 25
        b.budget_eur = float(b.budget_eur)
        return b


def new_project_id(brand: str) -> str:
    slug = "".join(c for c in brand.upper() if c.isalnum())[:8] or "FILM"
    return f"{slug}-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:4]}"


class Project:
    def __init__(self, pid: str):
        self.id = pid
        self.dir = PROJECTS_DIR / pid
        self.dir.mkdir(parents=True, exist_ok=True)
        for sub in ("work", "scenes", "audio", "output", "frames", "inputs"):
            (self.dir / sub).mkdir(exist_ok=True)
        self._lock = threading.Lock()
        self.state_file = self.dir / "state.json"
        if self.state_file.exists():
            self.state = json.loads(self.state_file.read_text(encoding="utf-8"))
        else:
            self.state = {"id": pid, "created": _now(), "status": "new",
                          "stages": {k: {"label": lbl, "status": "pending"} for k, lbl in STAGES},
                          "log": [], "licenses": [], "costs": [], "warnings": []}

    # ---------- folders ----------
    @property
    def out(self) -> Path:
        return self.dir / "output"

    @property
    def work(self) -> Path:
        return self.dir / "work"

    # ---------- state ----------
    def save(self) -> None:
        with self._lock:
            tmp = self.state_file.with_suffix(".tmp")
            tmp.write_text(json.dumps(self.state, indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(self.state_file)

    def log(self, msg: str, level: str = "info") -> None:
        line = {"t": _now(), "level": level, "msg": msg}
        print(f"[{self.id}] {level.upper()}: {msg}", flush=True)
        with self._lock:
            self.state["log"].append(line)
            self.state["log"] = self.state["log"][-500:]
        self.save()

    def warn(self, msg: str) -> None:
        with self._lock:
            if msg not in self.state["warnings"]:
                self.state["warnings"].append(msg)
        self.log(msg, "warning")

    def stage(self, key: str, status: str, detail: str = "") -> None:
        st = self.state["stages"][key]
        st["status"] = status
        st["detail"] = detail
        st["t_" + status] = time.time()
        self.save()

    def stage_done(self, key: str) -> bool:
        return self.state["stages"].get(key, {}).get("status") == "done"

    def add_license(self, entry: dict) -> None:
        with self._lock:
            self.state["licenses"].append(entry)
        self.save()

    def add_cost(self, provider: str, eur: float, note: str = "") -> None:
        with self._lock:
            self.state["costs"].append({"provider": provider, "eur": eur, "note": note})
        self.save()

    # ---------- JSON hand-off between agents ----------
    def write_json(self, name: str, data) -> Path:
        p = self.work / f"{name}.json"
        p.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return p

    def read_json(self, name: str):
        p = self.work / f"{name}.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    @property
    def brief(self) -> Brief:
        return Brief.from_dict(self.read_json("brief") or {})


def create_project(brief: Brief) -> Project:
    p = Project(new_project_id(brief.brand))
    p.write_json("brief", asdict(brief))
    p.state["brief"] = asdict(brief)
    p.save()
    return p


def list_projects() -> list[dict]:
    if not PROJECTS_DIR.exists():
        return []
    items = []
    for d in sorted(PROJECTS_DIR.iterdir(), reverse=True):
        sf = d / "state.json"
        if sf.exists():
            try:
                s = json.loads(sf.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                continue
            items.append({"id": s["id"], "status": s.get("status"), "created": s.get("created"),
                          "brand": s.get("brief", {}).get("brand"), "topic": s.get("brief", {}).get("topic")})
    return items


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
