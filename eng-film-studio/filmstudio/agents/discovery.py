"""TOOL DISCOVERY AGENT.

- Re-checks every registry entry: web reachability, GitHub licence (SPDX), archived flag, last push, stars.
- Searches GitHub for new open video/image generation projects and stores them as *candidates*.
- Never installs or integrates anything: candidates must be tested with `filmstudio benchmark` in an isolated
  ComfyUI workflow and approved by the user. A dated backup of the registry is kept before each update.
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import date

import requests

from ..config import CACHE_DIR, REGISTRY_FILE
from ..providers.base import USER_AGENT

GH = "https://api.github.com"


def _gh(path: str, params: dict | None = None) -> dict | None:
    try:
        r = requests.get(GH + path, params=params, timeout=20,
                         headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
        return r.json() if r.status_code == 200 else None
    except requests.RequestException:
        return None


def discover() -> dict:
    reg = json.loads(REGISTRY_FILE.read_text(encoding="utf-8"))
    today = date.today().isoformat()
    backup = CACHE_DIR / f"TOOL_REGISTRY.{today}.bak.json"
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    shutil.copy(REGISTRY_FILE, backup)
    changes = []
    for t in reg["tools"]:
        src = t.get("source", "")
        d = {"checked": today}
        m = re.match(r"https://github\.com/([^/]+)/([^/#?]+)", src)
        if m:
            info = _gh(f"/repos/{m.group(1)}/{m.group(2)}")
            if info:
                spdx = (info.get("license") or {}).get("spdx_id")
                d.update({"github_license": spdx, "archived": info.get("archived"), "pushed_at": info.get("pushed_at"),
                          "stars": info.get("stargazers_count")})
                if spdx and spdx != "NOASSERTION" and "unverified" in str(t.get("license", "")):
                    changes.append(f"{t['name']}: GitHub reports licence {spdx} (registry says '{t['license']}') - review")
            else:
                d["github"] = "unreachable or rate-limited"
        elif src.startswith("http"):
            try:
                r = requests.head(src, timeout=15, allow_redirects=True, headers={"User-Agent": USER_AGENT})
                d["http_status"] = r.status_code
            except requests.RequestException as e:
                d["http_status"] = f"error: {type(e).__name__}"
        t["discovery"] = d
    cands = []
    for q in ("text-to-video model in:name,description stars:>500 pushed:>2026-01-01",
              "image-to-video open weights stars:>300 pushed:>2026-01-01"):
        res = _gh("/search/repositories", {"q": q, "sort": "updated", "per_page": 15})
        for it in (res or {}).get("items", []):
            if any(it["html_url"].lower() == x.get("source", "").lower() for x in reg["tools"]):
                continue
            cands.append({"name": it["full_name"], "url": it["html_url"], "stars": it["stargazers_count"],
                          "license": (it.get("license") or {}).get("spdx_id"), "pushed_at": it["pushed_at"],
                          "status": "candidate - NOT integrated; test in isolation first"})
    reg["last_discovery"] = today
    REGISTRY_FILE.write_text(json.dumps(reg, indent=2, ensure_ascii=False), encoding="utf-8")
    (CACHE_DIR / "discovery_candidates.json").write_text(json.dumps(cands, indent=2), encoding="utf-8")
    return {"checked": len(reg["tools"]), "changes_to_review": changes, "new_candidates": len(cands),
            "backup": str(backup), "candidates_file": str(CACHE_DIR / "discovery_candidates.json")}
