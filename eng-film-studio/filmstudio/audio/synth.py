"""Original, procedurally generated music bed and sound effects (numpy). No third-party samples,
so there is no copyright risk. For a richer score, drop licensed tracks into library/music/."""
from __future__ import annotations

import wave
from pathlib import Path

import numpy as np

SR = 48000


def _write(path: Path, x: np.ndarray) -> Path:
    x = np.asarray(x, dtype=np.float32)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    peak = np.max(np.abs(x)) or 1.0
    x = (x / peak * 0.89 * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(x.tobytes())
    return path


def _smooth_noise(n: int, cutoff: float, rng) -> np.ndarray:
    """Fast coloured noise via FFT filtering."""
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec *= 1 / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(spec, n)


def _band_noise(n: int, lo: float, hi: float, rng) -> np.ndarray:
    spec = np.fft.rfft(rng.standard_normal(n))
    f = np.fft.rfftfreq(n, 1 / SR)
    spec *= ((f > lo) & (f < hi)).astype(float)
    return np.fft.irfft(spec, n)


def _note(freq: float, dur: float, detune: float = 0.004) -> np.ndarray:
    t = np.arange(int(dur * SR)) / SR
    wave_ = sum(np.sin(2 * np.pi * freq * (1 + d) * t) + 0.35 * np.sin(2 * np.pi * 2 * freq * (1 + d) * t)
                + 0.15 * np.sin(2 * np.pi * 3 * freq * (1 + d) * t) for d in (-detune, 0, detune))
    return wave_ / 3


def music_bed(duration: float, out: Path, bpm: int = 84, seed: int = 7, outro_at: float | None = None) -> Path:
    """Cinematic corporate bed: Am-F-C-G pads, pulsing sub, building hi-end, resolve on the end card."""
    rng = np.random.default_rng(seed)
    n = int(duration * SR)
    t = np.arange(n) / SR
    beat = 60 / bpm
    bar = beat * 4
    chords = [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [130.81, 196.0, 261.63], [196.0, 246.94, 293.66]]
    roots = [55.0, 43.65, 65.41, 49.0]
    pad = np.zeros(n)
    sub = np.zeros(n)
    i, start = 0, 0.0
    while start < duration:
        ch = chords[i % 4]
        seg_len = min(bar * 2, duration - start)
        s0, s1 = int(start * SR), int((start + seg_len) * SR)
        L = s1 - s0
        nt = np.zeros(L)
        for f in ch:
            w_ = _note(f, seg_len + 0.01)[:L]
            nt[:len(w_)] += w_
        env = np.minimum(1, np.minimum(np.arange(L) / (0.8 * SR), (L - np.arange(L)) / (0.8 * SR) + 0.2))
        pad[s0:s1] += nt * env
        # sub pulse on every beat
        for k in range(int(seg_len / beat)):
            p0 = s0 + int(k * beat * SR)
            pl = min(int(beat * SR), n - p0)
            if pl <= 0:
                break
            tt = np.arange(pl) / SR
            sub[p0:p0 + pl] += np.sin(2 * np.pi * roots[i % 4] * tt) * np.exp(-tt * 5)
        start += seg_len
        i += 1
    build = np.clip(t / (duration * 0.85), 0, 1) ** 2
    shimmer = _band_noise(n, 5000, 12000, rng) * 0.02 * build
    ticks = np.zeros(n)
    for k in range(int(duration / (beat / 2))):
        p0 = int(k * beat / 2 * SR)
        pl = min(int(0.03 * SR), n - p0)
        ticks[p0:p0 + pl] += _band_noise(pl, 6000, 14000, rng) * np.exp(-np.arange(pl) / (0.006 * SR)) * 0.08
    ticks *= np.clip((t - 6) / 10, 0, 1)
    mix = 0.22 * pad * (0.6 + 0.4 * build) + 0.5 * sub + shimmer + ticks
    if outro_at:
        o = int(outro_at * SR)
        if o < n:
            tt = np.arange(n - o) / SR
            mix[o:] += (np.sin(2 * np.pi * 55 * tt) * 0.9 + _smooth_noise(n - o, 300, rng) * 0.4) * np.exp(-tt * 1.6)
            mix[o:] *= np.clip(1 - tt / max(0.1, (n - o) / SR), 0.0, 1.0) * 0.5 + 0.5
    fade = int(1.5 * SR)
    mix[:int(0.5 * SR)] *= np.linspace(0, 1, int(0.5 * SR))
    mix[-fade:] *= np.linspace(1, 0, fade)
    left = mix + 0.02 * np.roll(mix, 480)
    right = mix + 0.02 * np.roll(mix, 720)
    return _write(out, np.stack([left, right], 1))


def sfx(kind: str, duration: float, out: Path, seed: int = 1) -> Path:
    rng = np.random.default_rng(seed)
    n = int(duration * SR)
    t = np.arange(n) / SR
    env = np.minimum(1, np.minimum(t / 0.4, (duration - t) / 0.6))
    if kind in ("road_rumble", "van_pass", "rain_road"):
        x = _smooth_noise(n, 180, rng) * 1.0 + _band_noise(n, 400, 2500, rng) * 0.08
        if kind == "van_pass":
            x *= np.exp(-((t - duration * 0.5) ** 2) / 0.8)
        if kind == "rain_road":
            x += _band_noise(n, 2000, 9000, rng) * 0.35
    elif kind in ("factory_hum", "factory_run"):
        x = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((50, 0.5), (100, 0.3), (150, 0.15)))
        x += _band_noise(n, 300, 3000, rng) * 0.1
        if kind == "factory_run":
            x += (np.sin(2 * np.pi * 1.5 * t) > 0.6) * _band_noise(n, 1500, 5000, rng) * 0.15
    elif kind == "city_ambience":
        x = _smooth_noise(n, 500, rng) * 0.6 + _band_noise(n, 800, 3000, rng) * 0.05
    elif kind == "forklift":
        x = _smooth_noise(n, 250, rng) * 0.6
        beep = (np.sin(2 * np.pi * 1.2 * t) > 0.3) * np.sin(2 * np.pi * 1350 * t) * 0.08
        x += beep
    elif kind == "dock_door":
        x = _band_noise(n, 100, 1500, rng) * np.exp(-((t - 0.8) ** 2) / 0.3) * 0.7 + _smooth_noise(n, 200, rng) * 0.2
    elif kind == "paper":
        x = _band_noise(n, 2000, 8000, rng) * (np.abs(np.sin(2 * np.pi * 0.7 * t)) ** 6) * 0.5
    elif kind == "whoosh":
        x = _band_noise(n, 300, 6000, rng) * np.exp(-((t - duration * 0.6) ** 2) / (duration * 0.05))
    else:
        x = _smooth_noise(n, 400, rng) * 0.3
    return _write(out, x * env)
