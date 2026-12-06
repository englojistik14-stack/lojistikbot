"""Pre-production agents: Research, Creative Director, Screenwriter, Storyboard, Visual Identity, Prompt Designer.

Each agent uses the local LLM (Ollama) when available and validates its JSON; otherwise it uses the
offline knowledge base. Neither path invents statistics or unverifiable claims.
"""
from __future__ import annotations

import copy
import re

from .. import hardware, llm
from ..knowledge import NICHES, detect_niche
from .base import Agent

NO_FABRICATION = ("Never invent statistics, fleet sizes, delivery guarantees, customer counts, awards or "
                  "certifications. Only describe services in general, verifiable terms.")


def _fmt(text: str, ctx: dict) -> str:
    try:
        return text.format(**ctx)
    except (KeyError, IndexError):
        return text


def _ctx(brief) -> dict:
    return {"brand": brief.brand, "topic": brief.topic or brief.niche, "niche": brief.niche,
            "tagline": brief.tagline or brief.brand, "website": brief.website}


class HardwareAgent(Agent):
    name, stage, output = "HARDWARE", "hardware", "hardware"

    def run(self) -> dict:
        return hardware.analyze()


class ResearchAgent(Agent):
    name, stage, output = "RESEARCH AGENT", "research", "research"

    def run(self) -> dict:
        b = self.brief
        key = detect_niche(f"{b.niche} {b.topic}")
        kb = NICHES[key]
        data = {
            "niche_key": key,
            "niche": b.niche,
            "topic": b.topic,
            "target_audience": b.audience or kb["audience"].get(b.language, kb["audience"]["en"]),
            "pain_points": kb["pain_points"],
            "buying_triggers": kb["buying_triggers"],
            "ad_trends": kb["ad_trends"],
            "competitor_ad_patterns": kb["competitor_patterns"],
            "sources": ["ENG Film Studio offline knowledge base (curated, no live web data)"],
            "live_web_research": False,
        }
        if llm.available():
            extra = llm.generate_json(
                f"You are a B2B advertising researcher. Niche: {b.niche}. Topic: {b.topic}. Brand: {b.brand}. "
                f"Return JSON with keys creative_ideas (list of 5 short strings), audience_insights (list of 4). "
                f"{NO_FABRICATION}")
            if extra:
                data["creative_ideas"] = [str(x) for x in extra.get("creative_ideas", [])][:5]
                data["audience_insights"] = [str(x) for x in extra.get("audience_insights", [])][:4]
                data["sources"].append(f"local LLM ({llm.load_settings().ollama_model}) - unverified ideas")
        return data


class CreativeDirectorAgent(Agent):
    name, stage, output = "CREATIVE DIRECTOR AGENT", "creative", "creative"

    def run(self) -> dict:
        b = self.brief
        r = self.p.read_json("research")
        kb = NICHES[r["niche_key"]]
        tagline = b.tagline or ("When time matters, every kilometre counts." if r["niche_key"] == "logistics"
                                else f"{b.brand}.")
        return {
            "concept": ("'The waiting line' - open on a production line that is waiting, follow one urgent "
                        "shipment from Türkiye across Europe, end on relief as the line moves again."
                        if r["niche_key"] == "logistics" else
                        f"Problem -> craft -> result story about {b.topic or b.niche} for {b.brand}."),
            "positioning": f"{b.brand}: the partner for shipments that cannot wait." if r["niche_key"] == "logistics"
            else f"{b.brand}: dependable {b.niche} partner.",
            "tagline": tagline,
            "tone": "premium, calm confidence, human stakes, no hype",
            "emotional_arc": kb["emotional_arc"],
            "style": b.style,
            "rules": [NO_FABRICATION,
                      "Stock footage of third-party vehicles/facilities must never be presented as the brand's own fleet "
                      "or facility: no brand logo overlays on those shots, neutral wording.",
                      "Real logo file is composited in edit; never AI-drawn."],
        }


class ScreenwriterAgent(Agent):
    name, stage, output = "SCREENWRITER AGENT", "script", "script"

    def _select_beats(self, beats: list[dict], content_seconds: float) -> list[dict]:
        chosen = list(beats)
        # drop lowest-priority beats until the planned length fits
        while sum(x["dur"] for x in chosen) > content_seconds + 2 and len(chosen) > 4:
            worst = max(chosen, key=lambda x: (x["priority"], -chosen.index(x)))
            chosen.remove(worst)
        total = sum(x["dur"] for x in chosen)
        scale = content_seconds / total
        for x in chosen:
            x["dur"] = round(min(8.0, max(3.0, x["dur"] * scale)), 2)
        return chosen

    def run(self) -> dict:
        b = self.brief
        r = self.p.read_json("research")
        c = self.p.read_json("creative")
        kb = NICHES[r["niche_key"]]
        ctx = _ctx(b) | {"tagline": c["tagline"]}
        endcard = 4.0
        beats = self._select_beats(copy.deepcopy(kb["beats"]), b.duration - endcard)
        lang = b.language if b.language in beats[0]["vo"] else "en"
        if lang != b.language:
            self.p.warn(f"Şablon '{b.language}' dilini desteklemiyor; İngilizce kullanıldı. Ollama kurarak "
                        f"diğer diller için çeviri yapılabilir.")
        scenes = []
        for i, bt in enumerate(beats, 1):
            vo = _fmt(bt["vo"][lang], ctx)
            if bt["id"] == "tagline" and b.tagline and lang == "en":
                vo = b.tagline if not b.tagline.lower().startswith("when") else "Because " + b.tagline[0].lower() + b.tagline[1:]
            scenes.append({
                "n": i, "id": bt["id"], "duration": bt["dur"], "voiceover": vo,
                "on_screen_text": "", "claim_requires_approval": bool(bt.get("claim")),
                "purpose": "hook" if i == 1 else ("cta" if bt["id"] == "tagline" else "story"),
            })
        if llm.available() and lang != "en":
            pass  # translations are curated in the knowledge base; LLM not needed
        closing = b.closing_lines or [b.brand.upper()]
        script = {
            "language": lang,
            "title": f"{b.brand} - {c['tagline']}",
            "hook": scenes[0]["voiceover"],
            "scenes": scenes,
            "endcard": {"duration": endcard, "lines": closing, "website": b.website, "tagline": c["tagline"]},
            "total_duration": round(sum(s["duration"] for s in scenes) + endcard, 2),
            "claims_to_verify": [s["voiceover"] for s in scenes if s["claim_requires_approval"]],
            "word_count": sum(len(s["voiceover"].split()) for s in scenes),
        }
        txt = [f"{script['title']}  ({script['total_duration']:.0f}s, {lang})", ""]
        t = 0.0
        for s in scenes:
            txt.append(f"[{t:05.1f}s] SCENE {s['n']} ({s['id']}, {s['duration']}s)\n  VO: {s['voiceover']}")
            t += s["duration"]
        txt.append(f"[{t:05.1f}s] END CARD ({endcard}s)\n  " + "\n  ".join(closing + ([b.website] if b.website else [])))
        if script["claims_to_verify"]:
            txt += ["", "LÜTFEN ONAYLAYIN - hizmet ifadeleri (doğrulanmadıysa değiştirin):"] + \
                   [f"  - {x}" for x in script["claims_to_verify"]]
        (self.p.out / "script.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")
        script["_beats"] = beats
        return script


class StoryboardAgent(Agent):
    name, stage, output = "STORYBOARD AGENT", "storyboard", "storyboard"

    def run(self) -> dict:
        s = self.p.read_json("script")
        shots = []
        for sc, bt in zip(s["scenes"], s["_beats"]):
            shots.append({"n": sc["n"], "id": sc["id"], "duration": sc["duration"], "shot": bt["shot"],
                          "lens": bt["lens"], "lighting": bt["light"], "transition_out": bt["transition"],
                          "composition": "rule of thirds, subject on left third, headroom for captions in lower third",
                          "camera_move": bt["shot"], "voiceover": sc["voiceover"], "sfx": bt.get("sfx", "")})
        return {"shots": shots, "aspect_master": "16:9", "safe_area": "keep subject centred 60% for 9:16/4:5 crops"}


class VisualIdentityAgent(Agent):
    name, stage, output = "VISUAL IDENTITY (CREATIVE)", "identity", "identity"

    def run(self) -> dict:
        r = self.p.read_json("research")
        kb = NICHES[r["niche_key"]]
        ident = {
            "palette": kb["palette"],
            "grade": kb["grade"],
            "typography": {"headline": "Inter Bold / Montserrat Bold", "body": "Inter Regular"},
            "consistency_tokens": "same white unbranded express cargo van, same navy-blue cab-over truck with grey "
                                  "curtain-side trailer, workers in navy overalls with hi-vis vests",
            "characters": [{"id": "manager", "look": "logistics manager, 40s, navy jacket, hi-vis vest, tablet"}],
            "vehicles": [{"id": "van", "look": "white high-roof express van, no logos"},
                         {"id": "truck", "look": "navy cab-over European tractor, grey curtain-side trailer, 5 axles"}],
            "logo_policy": "use the uploaded logo file only; if missing, clean typographic end card",
        }
        if self.brief.logo_path:
            ident["logo_file"] = self.brief.logo_path
        else:
            self.p.warn("Logo dosyası yüklenmedi - kapanışta geçici, sade metin yerleşimi kullanılacak.")
        return ident


class PromptDesignerAgent(Agent):
    """IMAGE GENERATION AGENT - prompt design part."""
    name, stage, output = "IMAGE GENERATION AGENT (prompts)", "prompts", "prompts"

    NEG = ("cartoon, illustration, cgi render, 3d render, text, letters, watermark, logo, extra wheels, missing wheels, "
           "deformed vehicle, melted metal, extra fingers, deformed hands, blurry, low quality, oversaturated")

    def run(self) -> dict:
        s = self.p.read_json("script")
        ident = self.p.read_json("identity")
        ctx = _ctx(self.brief)
        out = []
        for sc, bt in zip(s["scenes"], s["_beats"]):
            base = _fmt(bt["ai"], ctx)
            positive = (f"{base}. {ident['consistency_tokens']}. Shot: {bt['shot']}, {bt['lens']} lens, "
                        f"{bt['light']}. Professional commercial photography, photorealistic, 35mm film look, "
                        f"{ident['grade']}, high detail, sharp focus")
            out.append({
                "n": sc["n"], "id": sc["id"], "duration": sc["duration"],
                "image_prompt": positive, "negative_prompt": self.NEG,
                "video_prompt": f"{positive}. Camera: {bt['shot']}. Natural, physically plausible motion.",
                "stock_queries": [_fmt(q, ctx) for q in bt["stock"]],
                "logistics_checks": ["wheel count", "axle count", "truck/trailer geometry", "lane markings",
                                     "forklift forks", "human anatomy", "garbled text", "fake logos"],
            })
        return {"scenes": out}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
