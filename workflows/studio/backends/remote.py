"""Remote generation backends: a self-hosted ComfyUI server (e.g. on a rented
GPU) and paid video APIs.

SAFETY RULE (master brief section 3): paid services are NEVER called unless
BOTH conditions hold:
  1. STUDIO_ALLOW_PAID=1 is set for that run (explicit user approval), and
  2. the provider key is present in the environment / proxy.
Each call logs an estimated cost before it is made.
"""
from __future__ import annotations

import json
import os
import time
import urllib.request
from pathlib import Path

# Indicative list prices checked 2026-12; always re-check before approving.
PAID_PROVIDERS = {
    "fal_wan22_a14b": {"host": "fal.run", "env": "FAL_KEY", "usd_per_s": 0.08,
                       "notes": "Wan 2.2 A14B 720p on fal.ai; Apache-2.0 weights"},
    "fal_kling": {"host": "fal.run", "env": "FAL_KEY", "usd_per_s": 0.10,
                  "notes": "Kling 2.x Pro via fal.ai, 1080p; commercial per Kling ToS"},
    "google_veo3": {"host": "generativelanguage.googleapis.com", "env": "GEMINI_API_KEY",
                    "usd_per_s": 0.40, "notes": "Veo 3 with native audio, 720p/1080p"},
    "runway_gen4": {"host": "api.dev.runwayml.com", "env": "RUNWAYML_API_SECRET",
                    "usd_per_s": 0.12, "notes": "Gen-4 Turbo ~0.05/s, Gen-4 ~0.12/s"},
}


class PaidServiceNotApproved(RuntimeError):
    pass


def estimate_cost(provider: str, seconds: float) -> float:
    return round(PAID_PROVIDERS[provider]["usd_per_s"] * seconds, 2)


def guard_paid(provider: str, seconds: float) -> None:
    p = PAID_PROVIDERS[provider]
    cost = estimate_cost(provider, seconds)
    if os.environ.get("STUDIO_ALLOW_PAID") != "1":
        raise PaidServiceNotApproved(
            f"{provider}: estimated ${cost} for {seconds}s. Ask the user, then rerun with "
            f"STUDIO_ALLOW_PAID=1 and {p['env']} configured.")
    print(f"[paid] {provider}: approved, estimated ${cost}")


class ComfyUIClient:
    """Minimal client for a ComfyUI server's HTTP API (/prompt, /history, /view).

    Use workflows/comfyui/*.json exported in *API format*; placeholders such as
    "{{PROMPT}}", "{{NEGATIVE}}", "{{SEED}}", "{{WIDTH}}", "{{HEIGHT}}",
    "{{FRAMES}}" are substituted before submission.
    """

    def __init__(self, url: str | None = None):
        self.url = (url or os.environ.get("COMFYUI_URL", "http://127.0.0.1:8188")).rstrip("/")

    def run(self, workflow_file: Path, params: dict, out_dir: Path, timeout: int = 3600) -> list[Path]:
        text = workflow_file.read_text()
        for k, v in params.items():
            text = text.replace("{{%s}}" % k.upper(), json.dumps(v)[1:-1] if isinstance(v, str) else str(v))
        body = json.dumps({"prompt": json.loads(text)}).encode()
        req = urllib.request.Request(f"{self.url}/prompt", body, {"Content-Type": "application/json"})
        pid = json.loads(urllib.request.urlopen(req).read())["prompt_id"]
        t0 = time.time()
        while time.time() - t0 < timeout:
            hist = json.loads(urllib.request.urlopen(f"{self.url}/history/{pid}").read())
            if pid in hist:
                return self._download(hist[pid]["outputs"], out_dir)
            time.sleep(5)
        raise TimeoutError(f"ComfyUI job {pid} timed out")

    def _download(self, outputs: dict, out_dir: Path) -> list[Path]:
        out_dir.mkdir(parents=True, exist_ok=True)
        files = []
        for node in outputs.values():
            for item in node.get("gifs", []) + node.get("videos", []) + node.get("images", []):
                q = f"filename={item['filename']}&subfolder={item.get('subfolder', '')}&type={item.get('type', 'output')}"
                dst = out_dir / item["filename"]
                dst.write_bytes(urllib.request.urlopen(f"{self.url}/view?{q}").read())
                files.append(dst)
        return files
