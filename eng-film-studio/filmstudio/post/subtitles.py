"""Caption cues (SRT + styled ASS for burn-in, mobile-readable)."""
from __future__ import annotations

import re
from pathlib import Path

from . import graphics


def _chunks(text: str, max_chars: int = 42) -> list[str]:
    """Split into sentences, then split long sentences into balanced parts (no orphan words)."""
    import math
    out = []
    for sent in [p.strip() for p in re.split(r"(?<=[.!?])\s+", text) if p.strip()]:
        n = math.ceil(len(sent) / max_chars)
        if n <= 1:
            out.append(sent)
            continue
        clauses = [c.strip() for c in re.split(r"(?<=[,;:])\s+", sent) if c.strip()]
        if len(clauses) > 1 and all(len(c) <= max_chars for c in clauses):
            out.extend(clauses)  # natural break at punctuation
            continue
        words, target = sent.split(), len(sent) / n
        cur = ""
        for w in words:
            if cur and len(cur) + len(w) + 1 > target * 1.15 and len(out) < 999:
                out.append(cur)
                cur = w
            else:
                cur = f"{cur} {w}".strip()
        if cur:
            out.append(cur)
    merged = []
    for c in out:  # merge very short fragments into the previous cue
        if merged and len(c) < 12 and len(merged[-1]) + len(c) < max_chars + 10:
            merged[-1] += " " + c
        else:
            merged.append(c)
    return merged


def _whisper_words(wav: str):
    try:
        from faster_whisper import WhisperModel  # optional, MIT
    except ImportError:
        return None
    try:
        model = WhisperModel("small", device="auto", compute_type="int8")
        segs, _ = model.transcribe(wav, word_timestamps=True)
        return [w for s in segs for w in (s.words or [])]
    except Exception:  # noqa: BLE001
        return None


def build_cues(scenes: list[dict]) -> list[dict]:
    cues = []
    for x in scenes:
        chunks = _chunks(x["text"])
        total_chars = sum(len(c) for c in chunks) or 1
        t = x["vo_start"]
        vd = max(x["vo_dur"], 0.8)
        words = _whisper_words(x["vo"]) if x.get("vo") and Path(x["vo"]).exists() else None
        scene_end = x["start"] + x["duration"] - 0.05
        n_words = sum(len(c.split()) for c in chunks)
        if words and len(words) == n_words:  # exact word timings from faster-whisper
            k = 0
            for c in chunks:
                n = len(c.split())
                cues.append({"start": round(x["vo_start"] + words[k].start, 2),
                             "end": round(min(x["vo_start"] + words[k + n - 1].end + 0.15, scene_end), 2), "text": c})
                k += n
            continue
        for c in chunks:  # proportional timing by character count
            d = vd * len(c) / total_chars
            cues.append({"start": round(t, 2), "end": round(min(t + d + 0.15, scene_end), 2), "text": c})
            t += d
    return cues


def _ts(t: float, sep=",") -> str:
    h, rem = divmod(max(0, t), 3600)
    m, s = divmod(rem, 60)
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}{sep}{int(round((s - int(s)) * 1000)):03d}"


def write_srt(cues: list[dict], path: Path) -> None:
    lines = []
    for i, c in enumerate(cues, 1):
        lines += [str(i), f"{_ts(c['start'])} --> {_ts(c['end'])}", c["text"], ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def write_ass(cues: list[dict], path: Path, w: int, h: int) -> None:
    fp = graphics.font_path("bold")
    fname = "Arial"
    if fp:
        from PIL import ImageFont
        try:
            fname = ImageFont.truetype(fp, 10).getname()[0]
        except OSError:
            pass
    size = int(min(w, h) * (0.052 if w > h else 0.058))
    margin_v = int(h * (0.08 if w > h else 0.20))   # vertical formats: keep clear of platform UI
    margin_lr = int(w * 0.08)

    def ass_ts(t):
        hh, rem = divmod(max(0, t), 3600)
        mm, ss = divmod(rem, 60)
        return f"{int(hh)}:{int(mm):02d}:{ss:05.2f}"

    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,{fname},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H8C000000,-1,0,0,0,100,100,0,0,3,{max(6, size // 5)},0,2,{margin_lr},{margin_lr},{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = [f"Dialogue: 0,{ass_ts(c['start'])},{ass_ts(c['end'])},Cap,,0,0,0,,{{\\fad(120,120)}}{c['text']}"
          for c in cues]
    path.write_text(head + "\n".join(ev) + "\n", encoding="utf-8")
