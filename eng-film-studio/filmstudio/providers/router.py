"""PROVIDER ROUTER AGENT - picks the best free provider per scene, falls back, tracks quotas."""
from __future__ import annotations

from .base import Provider
from .browser import load_adapters
from .local import ComfyImageProvider, ComfyVideoProvider, PlaceholderProvider, UserLibraryProvider
from .stock import PexelsProvider, PixabayProvider, WikimediaProvider

# Scenes where real camera footage is more trustworthy than AI (vehicles, machinery, physics)
REALISM_CRITICAL = {"motorway", "night", "loading", "departure", "arrival", "tagline", "hook", "relief"}


class Router:
    def __init__(self, settings, log=print):
        self.s = settings
        self.log = log
        self.providers: dict[str, Provider] = {}
        for cls in (UserLibraryProvider, ComfyVideoProvider, PexelsProvider, PixabayProvider,
                    WikimediaProvider, ComfyImageProvider, PlaceholderProvider):
            p = cls(settings)
            self.providers[p.key] = p
        for a in load_adapters(settings):
            self.providers[a.key] = a
        self.status = {}
        for k, p in self.providers.items():
            if p.paid and settings.budget_eur <= 0:
                self.status[k] = (False, "ücretli - ZERO COST MODE")
                continue
            try:
                self.status[k] = p.available()
            except Exception as e:  # noqa: BLE001
                self.status[k] = (False, f"kontrol hatası: {e}")

    def order_for(self, scene: dict) -> list[str]:
        stock = ["pexels", "pixabay", "wikimedia"]
        ai = ["comfyui_video"] + [k for k in self.providers if k.startswith("browser:")]
        if scene["id"] in REALISM_CRITICAL:
            order = ["user_library", *stock, *ai, "comfyui_image"]
        else:
            order = ["user_library", *ai, *stock, "comfyui_image"]
        return [k for k in order if self.status.get(k, (False,))[0]] + ["placeholder"]

    def report(self) -> dict:
        return {k: {"available": v[0], "reason": v[1]} for k, v in self.status.items()}
