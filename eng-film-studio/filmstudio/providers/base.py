"""Provider interface + quota tracking."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path

import requests

from ..config import CACHE_DIR

USER_AGENT = "ENG-Film-Studio/0.1 (local desktop video tool; python-requests)"


@dataclass
class SceneAsset:
    path: str
    provider: str
    source_type: str            # user_footage | real_stock | ai_video | ai_image_animated | placeholder
    license: str
    attribution: str = ""
    source_url: str = ""
    native_width: int = 0
    native_height: int = 0
    asset_id: str = ""
    notes: list[str] = field(default_factory=list)
    commercial_ok: bool = True
    cost_eur: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


class ProviderUnavailable(RuntimeError):
    pass


class Provider:
    key = "base"
    kind = "video"
    paid = False
    hourly_limit: int | None = None

    def __init__(self, settings):
        self.s = settings

    def available(self) -> tuple[bool, str]:
        return False, "not implemented"

    def fetch(self, scene: dict, out_dir: Path, attempt: int, exclude: set[str]) -> SceneAsset:
        raise NotImplementedError

    # ---------- quota bookkeeping (respect free-tier limits) ----------
    def _usage_file(self) -> Path:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        return CACHE_DIR / "provider_usage.json"

    def record_call(self) -> None:
        f = self._usage_file()
        data = json.loads(f.read_text()) if f.exists() else {}
        now = time.time()
        calls = [t for t in data.get(self.key, []) if now - t < 3600] + [now]
        data[self.key] = calls
        f.write_text(json.dumps(data))

    def within_quota(self) -> bool:
        if not self.hourly_limit:
            return True
        f = self._usage_file()
        if not f.exists():
            return True
        now = time.time()
        calls = [t for t in json.loads(f.read_text()).get(self.key, []) if now - t < 3600]
        return len(calls) < int(self.hourly_limit * 0.9)  # keep a 10% safety margin


def download(url: str, dest: Path, headers: dict | None = None, timeout: int = 120) -> Path:
    h = {"User-Agent": USER_AGENT, **(headers or {})}
    with requests.get(url, headers=h, stream=True, timeout=timeout) as r:
        r.raise_for_status()
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as fh:
            for chunk in r.iter_content(1 << 20):
                fh.write(chunk)
        tmp.replace(dest)
    return dest
