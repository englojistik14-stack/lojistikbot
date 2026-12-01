"""Sound Designer toolkit: procedural, royalty-free cinematic sound design.

Everything here is synthesised from scratch (no samples, no third-party
music), so the result is 100% owned and safe for commercial use. For a
licensed composer track or VO, drop WAVs in assets/music or use tts.py.

Cue grammar used in shots.json  ->  "<type>@<seconds-into-shot>[:<gain dB>]"
  drop     water droplet hitting glass / liquid
  whoosh   air movement for camera moves / transitions
  shimmer  glassy high-frequency sparkle for reveals
  boom     sub impact for logo / end card
  pluck    single felt-piano note of the music motif
  riser    tension build before a reveal
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

SR = 48000
rng = np.random.default_rng(7)


def _env(n, a=0.005, d=0.3):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def _reverb_ir(seconds=3.2, damp=2.8):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    irs = []
    for _ in range(2):
        noise = rng.standard_normal(n) * np.exp(-damp * t)
        b, a = signal.butter(2, 9000 / (SR / 2), "low")
        irs.append(signal.lfilter(b, a, noise))
    ir = np.stack(irs, 1)
    return ir / np.abs(ir).max()


IR = _reverb_ir()


def reverb(x, wet=0.35):
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    w = np.stack([signal.fftconvolve(x[:, c], IR[:, c])[: len(x)] for c in range(2)], 1)
    w /= (np.abs(w).max() + 1e-9) / (np.abs(x).max() + 1e-9)
    return (1 - wet) * x + wet * w


def pink(n):
    w = rng.standard_normal(n)
    b = [0.049922035, -0.095993537, 0.050612699, -0.004408786]
    a = [1, -2.494956002, 2.017265875, -0.522189400]
    return signal.lfilter(b, a, w)


# ---- one-shots --------------------------------------------------------------
def drop(pitch=1.0):
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    f = (1500 * pitch) * np.exp(-t / 0.018) + 520 * pitch          # fast downward chirp
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.001, 0.06)
    ring = np.sin(2 * np.pi * 3200 * pitch * t) * _env(n, 0.0005, 0.12) * 0.25  # glass ring
    tick = rng.standard_normal(n) * _env(n, 0.0002, 0.003) * 0.4
    return reverb((body + ring + tick) * 0.8, 0.45)


def whoosh(seconds=1.4):
    n = int(seconds * SR)
    x = pink(n)
    out = np.zeros(n)
    centers = np.geomspace(300, 2600, 24)
    seg = n // len(centers)
    for i, fc in enumerate(centers):
        b, a = signal.butter(2, [fc * 0.7 / (SR / 2), min(0.99, fc * 1.4 / (SR / 2))], "band")
        s = slice(i * seg, (i + 1) * seg)
        out[s] = signal.lfilter(b, a, x)[s]
    out *= np.sin(np.linspace(0, np.pi, n)) ** 2
    out /= np.abs(out).max() + 1e-9
    st = np.stack([out * np.linspace(1, 0.4, n), out * np.linspace(0.4, 1, n)], 1)  # pan sweep
    return reverb(st * 0.5, 0.3)


def shimmer(seconds=2.5):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for k, f in enumerate([2093, 2637, 3136, 3951, 4186, 5274]):
        start = int(k * 0.09 * SR)
        e = np.zeros(n)
        e[start:] = _env(n - start, 0.002, 0.7)
        out += np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * e * (0.5 ** (k * 0.3))
    return reverb(out * 0.25, 0.6)


def boom(seconds=3.0):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    f = 42 + 50 * np.exp(-t / 0.08)
    sub = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.003, 0.9)
    b, a = signal.butter(2, 900 / (SR / 2), "low")
    hit = signal.lfilter(b, a, rng.standard_normal(n)) * _env(n, 0.001, 0.05)
    return reverb((sub * 0.9 + hit * 0.5), 0.25)


def riser(seconds=2.0):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    f = np.geomspace(180, 1400, n)
    tone = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.15
    b, a = signal.butter(2, 3000 / (SR / 2), "high")
    air = signal.lfilter(b, a, pink(n)) * 0.6
    return reverb((tone + air) * (t / seconds) ** 2.2, 0.4)


def piano(freq, seconds=4.0, vel=0.6):
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros(n)
    for h in range(1, 9):
        inharm = h * np.sqrt(1 + 0.0004 * h * h)
        out += np.sin(2 * np.pi * freq * inharm * t) * np.exp(-t * (0.9 + 0.55 * h)) / h ** 1.3
    hammer = signal.lfilter(*signal.butter(2, 2500 / (SR / 2)), rng.standard_normal(n)) * _env(n, 0.0005, 0.01)
    return reverb((out + hammer * 0.2) * _env(n, 0.004, 3.5) * vel, 0.5)


def pad(seconds, root=55.0):
    """Dark, slowly breathing bed: D minor add9 voicing, detuned partials + air."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    chord = [root * r for r in (1, 1.5, 2, 2.378, 3, 3.364, 4.49)]
    L = np.zeros(n); R = np.zeros(n)
    for i, f in enumerate(chord):
        lfo = 1 + 0.003 * np.sin(2 * np.pi * (0.07 + 0.013 * i) * t)
        amp = (0.5 / (1 + i * 0.6)) * (0.6 + 0.4 * np.sin(2 * np.pi * (0.05 + 0.01 * i) * t + i))
        L += np.sin(2 * np.pi * f * 0.998 * lfo * t) * amp
        R += np.sin(2 * np.pi * f * 1.002 * lfo * t + 0.5) * amp
    b, a = signal.butter(2, [2500 / (SR / 2), 9000 / (SR / 2)], "band")
    air = signal.lfilter(b, a, pink(n)) * 0.08
    st = np.stack([L + air, R + air[::-1]], 1)
    fade = np.minimum(1, np.minimum(t / 2.5, (seconds - t) / 1.5))[:, None]
    return st * np.clip(fade, 0, 1) * 0.12


FX = {"drop": drop, "whoosh": whoosh, "shimmer": shimmer, "boom": boom, "riser": riser}
MOTIF = [146.83, 220.0, 174.61, 293.66, 261.63, 220.0]   # D3 A3 F3 D4 C4 A3


def parse_cues(shots, starts) -> list[dict]:
    cues = []
    for s, t0 in zip(shots, starts):
        for c in s.sound_cues:
            kind, _, rest = c.partition("@")
            at, _, gain = rest.partition(":")
            cues.append({"type": kind, "t": t0 + float(at or 0), "gain_db": float(gain or 0)})
    return sorted(cues, key=lambda c: c["t"])


def render_mix(duration: float, cues: list[dict], out_wav: Path, music: bool = True) -> Path:
    n = int(duration * SR)
    mix = np.zeros((n + SR * 4, 2))
    if music:
        mix[:n] += pad(duration)
    note = 0
    for c in cues:
        start = int(c["t"] * SR)
        if c["type"] == "pluck":
            x = piano(MOTIF[note % len(MOTIF)], vel=0.5); note += 1
        elif c["type"] in FX:
            x = FX[c["type"]]()
            if c["type"] == "drop":
                x = drop(pitch=rng.uniform(0.85, 1.2))
        else:
            continue
        if x.ndim == 1:
            x = np.stack([x, x], 1)
        x = x * 10 ** (c["gain_db"] / 20)
        end = min(len(mix), start + len(x))
        mix[start:end] += x[: end - start]
    mix = mix[:n]
    tail = np.linspace(1, 0, int(0.6 * SR))[:, None]
    mix[-len(tail):] *= tail
    mix = np.tanh(mix * 1.2) / np.tanh(1.2)                 # gentle soft-clip
    mix /= np.abs(mix).max() + 1e-9
    mix *= 0.89                                             # -1 dBFS peak
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(out_wav, SR, (mix * 32767).astype(np.int16))
    (out_wav.with_suffix(".cues.json")).write_text(json.dumps(cues, indent=2))
    return out_wav
