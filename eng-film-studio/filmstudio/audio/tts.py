"""Voice-over with Piper (local, offline). Only voices whose model licence allows commercial use are
offered in commercial mode. Licences checked on the official MODEL_CARD files (2026-12-06)."""
from __future__ import annotations

import shutil
import subprocess
import wave
from pathlib import Path

from ..config import VOICES_DIR
from ..providers.base import download

HF = "https://huggingface.co/rhasspy/piper-voices/resolve/main"

VOICES = {
    # lang: {gender: (voice_id, hf_path, license, commercial_ok, length_scale)}
    "en": {"male": ("en_US-norman-medium", "en/en_US/norman/medium", "Public domain", True, 1.05),
           "male2": ("en_US-john-medium", "en/en_US/john/medium", "Public domain", True, 1.05),
           "female": ("en_US-libritts_r-medium", "en/en_US/libritts_r/medium", "CC BY 4.0 (attribution: LibriTTS-R)", True, 1.05)},
    "de": {"male": ("de_DE-thorsten-medium", "de/de_DE/thorsten/medium", "CC0", True, 1.05)},
    "fr": {"female": ("fr_FR-siwis-medium", "fr/fr_FR/siwis/medium", "CC BY 4.0 (attribution: SIWIS)", True, 1.05)},
    "ru": {"male": ("ru_RU-denis-medium", "ru/ru_RU/denis/medium", "CC0", True, 1.05),
           "male2": ("ru_RU-dmitri-medium", "ru/ru_RU/dmitri/medium", "CC0", True, 1.05)},
    # The only Turkish Piper voice is CC BY-NC-SA -> NOT for commercial ads. Used only if commercial_use=false.
    "tr": {"male": ("tr_TR-dfki-medium", "tr/tr_TR/dfki/medium", "CC BY-NC-SA 4.0 (NON-COMMERCIAL)", False, 1.0)},
}


def pick_voice(lang: str, gender: str, commercial: bool) -> tuple | None:
    options = VOICES.get(lang, {})
    order = [gender, "male", "female", "male2"]
    for g in order:
        v = options.get(g)
        if v and (v[3] or not commercial):
            return v
    return None


def ensure_voice(voice: tuple) -> Path:
    vid, hf_path = voice[0], voice[1]
    VOICES_DIR.mkdir(parents=True, exist_ok=True)
    onnx = VOICES_DIR / f"{vid}.onnx"
    for suffix in (".onnx", ".onnx.json"):
        p = VOICES_DIR / f"{vid}{suffix}"
        if not p.exists():
            download(f"{HF}/{hf_path}/{vid}{suffix}", p, timeout=600)
    return onnx


def synth_piper(text: str, model: Path, out: Path, length_scale: float = 1.0) -> Path:
    try:
        try:
            from piper_tts import PiperVoice, SynthesisConfig  # piper-tts >= 1.3
        except ImportError:
            from piper import PiperVoice, SynthesisConfig
        voice = PiperVoice.load(str(model))
        with wave.open(str(out), "wb") as wf:
            voice.synthesize_wav(text, wf, syn_config=SynthesisConfig(length_scale=length_scale))
        return out
    except ImportError:
        exe = shutil.which("piper")
        if not exe:
            raise RuntimeError("Piper kurulu değil: pip install piper-tts")
        subprocess.run([exe, "-m", str(model), "-f", str(out)], input=text, text=True, check=True, timeout=300)
        return out


def synth_espeak(text: str, lang: str, out: Path) -> Path:
    exe = shutil.which("espeak-ng")
    if not exe:
        raise RuntimeError("espeak-ng bulunamadı")
    subprocess.run([exe, "-v", lang, "-s", "150", "-w", str(out), text], check=True, timeout=120)
    return out


def synthesize(text: str, lang: str, gender: str, commercial: bool, out: Path) -> dict:
    """Returns {path, engine, voice, license, warnings}."""
    v = pick_voice(lang, gender, commercial)
    if v:
        model = ensure_voice(v)
        synth_piper(text, model, out, v[4])
        return {"path": str(out), "engine": "piper", "voice": v[0], "license": v[2], "warnings": []}
    warn = (f"'{lang}' için ticari kullanıma uygun doğal Piper sesi yok. Öneri: kendi seslendirmenizi "
            f"(voiceover.wav) yükleyin veya lisanslı bir sesle kaydedin.")
    synth_espeak(text, lang, out)
    return {"path": str(out), "engine": "espeak-ng", "voice": lang, "license": "espeak-ng output (GPL engine; "
            "generated audio is not GPL-encumbered)", "warnings": [warn, "espeak-ng robotik sesdir - yayın kalitesi değil"]}
