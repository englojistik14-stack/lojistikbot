"""Optional local LLM (Ollama). Zero cost, runs on the user's PC.

If Ollama is not running, every agent falls back to its built-in template engine,
so the pipeline never depends on a paid API.
"""
from __future__ import annotations

import base64
import json
import re
from pathlib import Path

import requests

from .config import load_settings


def available(model: str | None = None) -> bool:
    s = load_settings()
    try:
        r = requests.get(f"{s.ollama_url}/api/tags", timeout=2)
        if r.status_code != 200:
            return False
        names = [m.get("name", "") for m in r.json().get("models", [])]
        target = model or s.ollama_model
        return any(n == target or n.startswith(target.split(":")[0]) for n in names)
    except requests.RequestException:
        return False


def generate_json(prompt: str, system: str = "", model: str | None = None, images: list[Path] | None = None,
                  timeout: int = 240) -> dict | None:
    """Ask the local model for a JSON object. Returns None on any failure."""
    s = load_settings()
    payload = {"model": model or s.ollama_model, "prompt": prompt, "system": system, "stream": False,
               "format": "json", "options": {"temperature": 0.7}}
    if images:
        payload["images"] = [base64.b64encode(Path(p).read_bytes()).decode() for p in images]
    try:
        r = requests.post(f"{s.ollama_url}/api/generate", json=payload, timeout=timeout)
        r.raise_for_status()
        text = r.json().get("response", "")
    except requests.RequestException:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.S)
        if m:
            try:
                return json.loads(m.group(0))
            except json.JSONDecodeError:
                return None
    return None
