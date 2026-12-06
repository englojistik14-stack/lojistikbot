"""Generic Playwright adapter for free web generators - DISABLED by default.

An adapter only runs when ALL of these are true:
  1. settings.allow_browser_adapters is true,
  2. adapters/<name>.json exists with "automation_permitted_verified": true - set by the user AFTER reading
     that site's Terms of Service (most consumer generators forbid automated access),
  3. the site needs no login/CAPTCHA at that moment.

CAPTCHA / human verification / login walls are never bypassed: the adapter stops and reports `needs_human`.
No hidden/private APIs are called - the adapter only drives the public page like a user would.

adapters/<name>.json example:
{
  "name": "example", "url": "https://example.com/generate", "automation_permitted_verified": false,
  "tos_url": "...", "commercial_use": "unknown", "watermark": "unknown",
  "selectors": {"prompt": "textarea", "submit": "button:has-text('Generate')",
                "result_video": "video source, video", "upload": "input[type=file]"},
  "timeout_s": 600
}
"""
from __future__ import annotations

import json
from pathlib import Path

from ..config import ROOT
from .base import Provider, ProviderUnavailable, SceneAsset, download

ADAPTER_DIR = ROOT / "adapters"
CAPTCHA_MARKERS = ["recaptcha", "hcaptcha", "challenges.cloudflare.com", "turnstile", "captcha"]


class NeedsHuman(ProviderUnavailable):
    pass


class BrowserAdapterProvider(Provider):
    def __init__(self, settings, cfg_path: Path):
        super().__init__(settings)
        self.cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        self.key = f"browser:{self.cfg['name']}"

    def available(self):
        if not self.s.allow_browser_adapters:
            return False, "tarayıcı adaptörleri ayarlarda kapalı"
        if not self.cfg.get("automation_permitted_verified"):
            return False, "kullanım şartları otomasyon için doğrulanmadı"
        if self.s.commercial_use and self.cfg.get("commercial_use") not in ("yes", True):
            return False, "ticari kullanım izni doğrulanmadı"
        try:
            import playwright  # noqa: F401
        except ImportError:
            return False, "playwright kurulu değil (pip install playwright)"
        return True, "ok"

    def fetch(self, scene, out_dir, attempt, exclude):
        from playwright.sync_api import sync_playwright
        sel = self.cfg["selectors"]
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=False)
            page = browser.new_page()
            page.goto(self.cfg["url"], wait_until="domcontentloaded")
            if any(m in page.content().lower() for m in CAPTCHA_MARKERS):
                browser.close()
                raise NeedsHuman(f"{self.cfg['name']}: insan doğrulaması gerekiyor - işlem duraklatıldı")
            page.fill(sel["prompt"], scene["video_prompt"][:1000])
            page.click(sel["submit"])
            loc = page.locator(sel["result_video"]).first
            loc.wait_for(state="attached", timeout=self.cfg.get("timeout_s", 600) * 1000)
            src = loc.get_attribute("src")
            browser.close()
        if not src:
            raise ProviderUnavailable("sonuç videosu bulunamadı")
        dest = out_dir / f"scene_{scene['n']:02d}_{self.cfg['name']}.mp4"
        download(src, dest)
        return SceneAsset(path=str(dest), provider=self.key, source_type="ai_video",
                          license=f"see {self.cfg.get('tos_url', 'site ToS')}", asset_id=f"{self.key}:{dest.name}",
                          notes=[f"watermark: {self.cfg.get('watermark', 'unknown')}"])


def load_adapters(settings) -> list[BrowserAdapterProvider]:
    if not ADAPTER_DIR.exists():
        return []
    return [BrowserAdapterProvider(settings, p) for p in sorted(ADAPTER_DIR.glob("*.json"))]
