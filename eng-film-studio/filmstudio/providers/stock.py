"""Free, commercially usable stock footage via official APIs (Pexels, Pixabay, Wikimedia Commons).

All three are official APIs - no scraping. Keys for Pexels/Pixabay are free and registered by the user.
"""
from __future__ import annotations

import re
from pathlib import Path

import requests

from .base import Provider, ProviderUnavailable, SceneAsset, USER_AGENT, download


def _pick_query(scene: dict, attempt: int) -> tuple[str, int]:
    qs = scene["stock_queries"] or [scene["id"]]
    return qs[attempt % len(qs)], attempt // len(qs)


class PexelsProvider(Provider):
    key = "pexels"
    hourly_limit = 200  # Pexels default: 200 req/hour, 20,000/month

    def available(self):
        if not self.s.pexels_api_key:
            return False, "Pexels API anahtarı yok (ücretsiz: pexels.com/api)"
        if not self.within_quota():
            return False, "Pexels saatlik kota sınırına yaklaşıldı"
        return True, "ok"

    def fetch(self, scene, out_dir: Path, attempt: int, exclude: set[str]) -> SceneAsset:
        q, page_offset = _pick_query(scene, attempt)
        self.record_call()
        r = requests.get("https://api.pexels.com/videos/search",
                         params={"query": q, "orientation": "landscape", "per_page": 15, "page": 1 + page_offset},
                         headers={"Authorization": self.s.pexels_api_key, "User-Agent": USER_AGENT}, timeout=30)
        if r.status_code == 429:
            raise ProviderUnavailable("Pexels rate limit")
        r.raise_for_status()
        for v in r.json().get("videos", []):
            vid = f"pexels:{v['id']}"
            if vid in exclude or v.get("duration", 0) < 3:
                continue
            files = [f for f in v.get("video_files", []) if f.get("file_type") == "video/mp4" and f.get("width")]
            if not files:
                continue
            files.sort(key=lambda f: (abs(f["width"] - 1920), -f["width"]))
            f = files[0]
            dest = out_dir / f"scene_{scene['n']:02d}_pexels_{v['id']}.mp4"
            download(f["link"], dest)
            user = v.get("user", {})
            return SceneAsset(path=str(dest), provider=self.key, source_type="real_stock",
                              license="Pexels License (free commercial use, no attribution required; "
                                      "no standalone redistribution)",
                              attribution=f"Video by {user.get('name', 'unknown')} on Pexels",
                              source_url=v.get("url", ""), native_width=f["width"], native_height=f["height"],
                              asset_id=vid, notes=[f"query: {q}"])
        raise ProviderUnavailable(f"Pexels: '{q}' için uygun video bulunamadı")


class PixabayProvider(Provider):
    key = "pixabay"
    hourly_limit = 100 * 60  # Pixabay: 100 requests / 60 s

    def available(self):
        if not self.s.pixabay_api_key:
            return False, "Pixabay API anahtarı yok (ücretsiz: pixabay.com/api/docs)"
        return True, "ok"

    def fetch(self, scene, out_dir: Path, attempt: int, exclude: set[str]) -> SceneAsset:
        q, page_offset = _pick_query(scene, attempt)
        self.record_call()
        r = requests.get("https://pixabay.com/api/videos/",
                         params={"key": self.s.pixabay_api_key, "q": q[:100], "per_page": 20, "page": 1 + page_offset,
                                 "safesearch": "true"}, headers={"User-Agent": USER_AGENT}, timeout=30)
        r.raise_for_status()
        for h in r.json().get("hits", []):
            vid = f"pixabay:{h['id']}"
            if vid in exclude or h.get("duration", 0) < 3:
                continue
            vids = h.get("videos", {})
            f = vids.get("large") if vids.get("large", {}).get("url") else vids.get("medium")
            if not f or not f.get("url"):
                continue
            dest = out_dir / f"scene_{scene['n']:02d}_pixabay_{h['id']}.mp4"
            download(f["url"], dest)
            return SceneAsset(path=str(dest), provider=self.key, source_type="real_stock",
                              license="Pixabay Content License (free commercial use; no standalone redistribution)",
                              attribution=f"Video by {h.get('user', 'unknown')} on Pixabay",
                              source_url=h.get("pageURL", ""), native_width=f.get("width", 0),
                              native_height=f.get("height", 0), asset_id=vid, notes=[f"query: {q}"])
        raise ProviderUnavailable(f"Pixabay: '{q}' için uygun video bulunamadı")


class WikimediaProvider(Provider):
    """Wikimedia Commons - no key. Only CC0 / Public Domain / CC BY are accepted.
    CC BY-SA is rejected: share-alike would apply to the finished commercial ad."""
    key = "wikimedia"
    hourly_limit = 500
    OK = re.compile(r"^(cc0|public domain|pd|cc by \d|cc-by-\d|cc by$)", re.I)

    def available(self):
        if not self.s.allow_wikimedia:
            return False, "Ayarlarda kapalı"
        return True, "ok"

    def fetch(self, scene, out_dir: Path, attempt: int, exclude: set[str]) -> SceneAsset:
        q, _ = _pick_query(scene, attempt)
        self.record_call()
        r = requests.get("https://commons.wikimedia.org/w/api.php", params={
            "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 20,
            "gsrsearch": f"filetype:video {q}", "prop": "imageinfo",
            "iiprop": "url|size|mime|extmetadata"}, headers={"User-Agent": USER_AGENT}, timeout=30)
        r.raise_for_status()
        pages = sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
        for pg in pages:
            ii = (pg.get("imageinfo") or [{}])[0]
            meta = ii.get("extmetadata", {})
            lic = re.sub("<[^>]+>", "", meta.get("LicenseShortName", {}).get("value", "")).strip()
            vid = f"wikimedia:{pg.get('pageid')}"
            if vid in exclude or not self.OK.match(lic) or "sa" in lic.lower().split():
                continue
            if "-sa" in lic.lower() or " sa " in f" {lic.lower()} ":
                continue
            if (ii.get("width") or 0) < 1280 or float(ii.get("duration") or 5) < 3:
                continue
            ext = ii["url"].rsplit(".", 1)[-1][:5]
            dest = out_dir / f"scene_{scene['n']:02d}_wikimedia_{pg.get('pageid')}.{ext}"
            download(ii["url"], dest)
            artist = re.sub("<[^>]+>", "", meta.get("Artist", {}).get("value", "unknown")).strip()
            return SceneAsset(path=str(dest), provider=self.key, source_type="real_stock", license=lic,
                              attribution=f"{pg.get('title')} by {artist}, {lic}, via Wikimedia Commons",
                              source_url=ii.get("descriptionurl", ""), native_width=ii.get("width", 0),
                              native_height=ii.get("height", 0), asset_id=vid, notes=[f"query: {q}"])
        raise ProviderUnavailable(f"Wikimedia: '{q}' için uygun lisanslı video bulunamadı")
