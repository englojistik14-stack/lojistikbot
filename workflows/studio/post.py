"""Film Editor + VFX Specialist toolkit: retime, interpolate, super-resolve,
grade, assemble, title, mix and deliver. Built on FFmpeg + PyTorch.

Resolution honesty: every delivery writes a sidecar JSON with
`native_resolution` (what the generator rendered) next to
`delivery_resolution`, and `upscaled: true/false`.
"""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

from . import config

FFMPEG = shutil.which("ffmpeg") or "ffmpeg"

# ---------------------------------------------------------------------------
# Looks (Colourist). Expressed as FFmpeg filter chains on top of a neutral
# input. Add new looks here or drop .cube LUTs into assets/luts/.
# ---------------------------------------------------------------------------
LOOKS = {
    "neutral_premium": "eq=contrast=1.05:saturation=1.02,unsharp=5:5:0.35",
    "noir_gold": (
        "colorbalance=rs=-0.04:gs=-0.01:bs=0.05:rm=0.02:gm=0.0:bm=-0.02:rh=0.07:gh=0.03:bh=-0.06,"
        "curves=master='0/0 0.12/0.07 0.5/0.5 0.85/0.9 1/0.97',"
        "eq=contrast=1.08:saturation=0.92:gamma=0.97,unsharp=5:5:0.3"
    ),
    "fresh_aqua": (
        "colorbalance=bs=0.06:gs=0.02:rh=0.02:bh=0.03,"
        "curves=master='0/0.02 0.5/0.52 1/0.98',eq=contrast=1.04:saturation=1.08"
    ),
    "warm_luxury": (
        "colorbalance=rs=0.02:bs=-0.02:rm=0.04:bm=-0.03:rh=0.05:bh=-0.04,"
        "curves=master='0/0 0.25/0.21 0.75/0.79 1/1',eq=contrast=1.06:saturation=1.05"
    ),
}


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed:\n" + " ".join(cmd) + "\n" + r.stderr[-3000:])


def probe_duration(path: Path) -> float:
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                        "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    return float(r.stdout.strip())


# ---------------------------------------------------------------------------
# Super-resolution: Real-ESRGAN "realesr-general-x4v3" (BSD-3, compact
# SRVGGNet, ~1.2M params, CPU friendly). Re-implemented here to avoid the
# unmaintained basicsr dependency; weights in STUDIO_MODELS_DIR/realesrgan/.
# ---------------------------------------------------------------------------
def _srvgg(num_feat=64, num_conv=32, upscale=4):
    import torch.nn as nn
    import torch.nn.functional as F

    class SRVGGNetCompact(nn.Module):
        def __init__(self):
            super().__init__()
            self.upscale = upscale
            body = [nn.Conv2d(3, num_feat, 3, 1, 1), nn.PReLU(num_parameters=num_feat)]
            for _ in range(num_conv):
                body += [nn.Conv2d(num_feat, num_feat, 3, 1, 1), nn.PReLU(num_parameters=num_feat)]
            body += [nn.Conv2d(num_feat, 3 * upscale * upscale, 3, 1, 1)]
            self.body = nn.ModuleList(body)
            self.upsampler = nn.PixelShuffle(upscale)

        def forward(self, x):
            out = x
            for layer in self.body:
                out = layer(out)
            return self.upsampler(out) + F.interpolate(x, scale_factor=self.upscale, mode="nearest")

    return SRVGGNetCompact()


def super_resolve(frames: np.ndarray, weights: Path, blend: float = 0.7, batch: int = 2) -> np.ndarray:
    """4x Real-ESRGAN, blended with Lanczos to keep natural texture
    (pure GAN SR over-smooths skin and liquid)."""
    import cv2
    import torch

    net = _srvgg()
    sd = torch.load(weights, map_location="cpu")
    net.load_state_dict(sd.get("params", sd.get("params_ema", sd)))
    net.eval()
    out = []
    with torch.inference_mode():
        for i in range(0, len(frames), batch):
            x = torch.from_numpy(frames[i:i + batch]).permute(0, 3, 1, 2).float() / 255
            y = net(x).clamp(0, 1).permute(0, 2, 3, 1).numpy()
            for f, g in zip(frames[i:i + batch], y):
                lz = cv2.resize(f, (g.shape[1], g.shape[0]), interpolation=cv2.INTER_LANCZOS4) / 255.0
                out.append(((blend * g + (1 - blend) * lz) * 255).round().astype(np.uint8))
    return np.stack(out)


def frames_to_video(frames: np.ndarray, fps: float, out: Path, crf: int = 12) -> Path:
    h, w = frames.shape[1:3]
    out.parent.mkdir(parents=True, exist_ok=True)
    p = subprocess.Popen([FFMPEG, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                          "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-c:v", "libx264",
                          "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv444p", str(out)],
                         stdin=subprocess.PIPE)
    p.stdin.write(frames.tobytes())
    p.stdin.close()
    p.wait()
    return out


def conform_shot(src: Path, out: Path, *, native_fps: int, target_fps: int, speed: float,
                 duration: float, width: int, height: int, look: str, interp: str = "mci") -> Path:
    """Retime (slow motion), motion-interpolate to delivery fps, scale/crop to
    delivery frame, grade. `speed` < 1 slows the action down."""
    pts = 1.0 / speed
    interp_f = (f"minterpolate=fps={target_fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1"
                if interp == "mci" else f"framerate=fps={target_fps}")
    vf = ",".join([
        f"setpts={pts:.4f}*PTS",
        interp_f,
        f"tpad=stop={target_fps}:stop_mode=clone,fps={target_fps}",   # cover the last source frame; exact length via -frames:v
        f"scale={width}:{height}:force_original_aspect_ratio=increase:flags=lanczos",
        f"crop={width}:{height}",
        LOOKS.get(look, LOOKS["neutral_premium"]),
        "format=yuv420p",
    ])
    run([FFMPEG, "-y", "-loglevel", "error", "-r", str(native_fps), "-i", str(src), "-vf", vf,
         "-frames:v", str(round(duration * target_fps)), "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "12",
         str(out)])
    return out


def assemble(clips: list[Path], transitions: list[str], durations: list[float], out: Path,
             xfade: float = 0.5) -> tuple[Path, list[float]]:
    """Cut list with per-shot transition_in: cut | dissolve | fade_black.
    Returns the start time of every shot on the timeline (for sound cues)."""
    inputs = []
    for c in clips:
        inputs += ["-i", str(c)]
    # normalise every input to one timebase so concat/xfade can be chained
    filters = []
    for i in range(len(clips)):
        fade = ",fade=t=in:st=0:d=0.8" if i == 0 and transitions[0] == "fade_black" else ""
        filters.append(f"[{i}:v]settb=AVTB,setpts=PTS-STARTPTS{fade}[n{i}]")
    label, t, starts = "[n0]", durations[0], [0.0]
    for i in range(1, len(clips)):
        tr = transitions[i]
        nxt = f"[n{i}]"
        o = f"[v{i}]"
        if tr in ("dissolve", "fade_black"):
            kind = "fade" if tr == "dissolve" else "fadeblack"
            off = t - xfade
            filters.append(f"{label}{nxt}xfade=transition={kind}:duration={xfade}:offset={off:.3f},settb=AVTB{o}")
            starts.append(off)
            t = off + durations[i]
        else:
            filters.append(f"{label}{nxt}concat=n=2:v=1:a=0,settb=AVTB{o}")
            starts.append(t)
            t += durations[i]
        label = o
    fc = ";".join(filters)
    run([FFMPEG, "-y", "-loglevel", "error", *inputs, "-filter_complex", fc, "-map", label,
         "-c:v", "libx264", "-preset", "medium", "-crf", "12", "-pix_fmt", "yuv420p", str(out)])
    return out, starts


def endcard_overlay(width: int, height: int, brand: str, tagline: str, out_png: Path,
                    font: Path | None = None, sub_font: Path | None = None,
                    layout: str = "right") -> Path:
    """Typography for the pack-shot / end card, rendered with Pillow for proper
    tracking (letter-spacing) and anti-aliasing.

    layout "right": brand block centred in the right third (keeps a centred
    product clear). layout "bottom": centred lower third over a dark gradient.
    Tagline segments separated by "·" are stacked on their own lines.
    """
    from PIL import Image, ImageDraw, ImageFont, ImageFilter

    font = font or _font("CormorantGaramond")
    sub_font = sub_font or font
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    big = ImageFont.truetype(str(font), int(height * 0.075))
    small = ImageFont.truetype(str(sub_font), int(height * 0.022))
    if layout == "bottom":
        grad = Image.new("L", (1, height))
        for yy in range(height):
            k = max(0.0, (yy / height - 0.68) / 0.32)
            grad.putpixel((0, yy), int(215 * min(1.0, k) ** 1.4))
        img.paste((0, 0, 0, 255), (0, 0, width, height), grad.resize((width, height)))
        cx, y0 = width / 2, int(height * 0.79)
    else:
        cx, y0 = width * 0.79, int(height * 0.40)

    txt = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    d = ImageDraw.Draw(txt)

    def tracked(text, f, y, track, fill):
        widths = [d.textlength(ch, font=f) for ch in text]
        total = sum(widths) + track * (len(text) - 1)
        x = cx - total / 2
        for ch, w in zip(text, widths):
            d.text((x, y), ch, font=f, fill=fill)
            x += w + track

    tracked(brand.upper(), big, y0, int(height * 0.022), (240, 226, 196, 255))
    y = y0 + int(height * 0.115)
    lines = [t.strip() for t in tagline.split("·")] if layout != "bottom" else [tagline]
    if layout != "bottom":                      # hairline rule between brand and tagline
        d.line([(cx - height * 0.05, y - height * 0.018), (cx + height * 0.05, y - height * 0.018)],
               fill=(200, 170, 110, 200), width=max(1, height // 900))
    for line in filter(None, lines):
        tracked(line.upper(), small, y, int(height * 0.010), (220, 214, 200, 230))
        y += int(height * 0.045)
    glow = txt.filter(ImageFilter.GaussianBlur(height * 0.006))
    out = Image.alpha_composite(Image.alpha_composite(img, glow), txt)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    out.save(out_png)
    return out_png


def _font(name: str) -> Path:
    for p in sorted((config.ASSETS / "fonts").glob(f"{name}*.ttf")):
        return p
    return Path("/usr/share/fonts/truetype/freefont/FreeSerif.ttf")


def finish(picture: Path, audio: Path, overlay: Path | None, overlay_start: float, out: Path,
           codec: str = "h264", lufs: int = -14, grain: float = 3.0, vignette: bool = True) -> Path:
    vf = []
    if vignette:
        vf.append("vignette=angle=PI/5:mode=forward")
    if grain:
        vf.append(f"noise=alls={grain}:allf=t")
    chain = ",".join(vf) or "null"
    inputs = ["-i", str(picture), "-i", str(audio)]
    if overlay:
        inputs += ["-loop", "1", "-i", str(overlay)]
        fc = (f"[0:v]{chain}[base];[2:v]format=rgba,fade=t=in:st={overlay_start:.2f}:d=1.2:alpha=1[ov];"
              f"[base][ov]overlay=0:0:shortest=1,format=yuv420p[v]")
    else:
        fc = f"[0:v]{chain},format=yuv420p[v]"
    fc += f";[1:a]loudnorm=I={lufs}:TP=-1.5:LRA=9,alimiter=limit=0.84:level=false,aresample=48000[a]"  # true-peak safety
    run([FFMPEG, "-y", "-loglevel", "error", *inputs, "-filter_complex", fc, "-map", "[v]",
         "-map", "[a]", *config.CODECS[codec], "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
         "-shortest", str(out)])
    return out


def derive(master: Path, out: Path, width: int, height: int, codec: str, mode: str = "scale") -> Path:
    """Derive another delivery (4K upscale, H.265, vertical/square reframes)."""
    if mode == "scale":
        vf = f"scale={width}:{height}:flags=lanczos,unsharp=5:5:0.4"
    else:  # centre reframe crop
        vf = (f"scale=-2:{height}:flags=lanczos,crop={width}:{height}" if width < height
              else f"scale={width}:-2:flags=lanczos,crop={width}:{height}")
    run([FFMPEG, "-y", "-loglevel", "error", "-i", str(master), "-vf", vf,
         *config.CODECS[codec], "-c:a", "copy", str(out)])
    return out


def write_sidecar(video: Path, info: dict) -> None:
    video.with_suffix(".json").write_text(json.dumps(info, indent=2))
