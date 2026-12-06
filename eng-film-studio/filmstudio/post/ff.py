"""Thin FFmpeg/ffprobe helpers."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


class FFmpegError(RuntimeError):
    pass


def ffmpeg_bin() -> str:
    b = shutil.which("ffmpeg")
    if not b:
        raise FFmpegError("FFmpeg bulunamadı. Kurulum: Windows 'winget install Gyan.FFmpeg', "
                          "macOS 'brew install ffmpeg', Linux 'sudo apt install ffmpeg'.")
    return b


def run(args: list, timeout: int = 1800) -> str:
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-y", *[str(a) for a in args]]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if p.returncode != 0:
        raise FFmpegError(f"ffmpeg failed: {' '.join(cmd[-12:])}\n{p.stderr[-2000:]}")
    return p.stderr


def run_stderr(args: list, timeout: int = 600) -> str:
    """Run ffmpeg and return stderr even with analysis filters (loglevel info)."""
    cmd = [ffmpeg_bin(), "-hide_banner", "-nostats", *[str(a) for a in args]]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return p.stderr


def probe(path: Path) -> dict:
    exe = shutil.which("ffprobe")
    if not exe:
        raise FFmpegError("ffprobe bulunamadı")
    p = subprocess.run([exe, "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
                       capture_output=True, text=True, timeout=60)
    if p.returncode != 0:
        raise FFmpegError(p.stderr)
    data = json.loads(p.stdout)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), None)
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), None)
    info = {"duration": float(data.get("format", {}).get("duration", 0) or 0),
            "size_bytes": int(data.get("format", {}).get("size", 0) or 0),
            "has_audio": a is not None}
    if v:
        num, den = (v.get("r_frame_rate") or "0/1").split("/")
        info.update({"width": v.get("width"), "height": v.get("height"), "vcodec": v.get("codec_name"),
                     "fps": round(float(num) / float(den or 1), 2) if float(den or 1) else 0,
                     "pix_fmt": v.get("pix_fmt")})
    if a:
        info.update({"acodec": a.get("codec_name"), "sample_rate": a.get("sample_rate")})
    return info


def duration(path: Path) -> float:
    return probe(path)["duration"]


def extract_frames(video: Path, out_dir: Path, count: int = 3, prefix: str = "f") -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    d = max(duration(video), 0.1)
    frames = []
    for i in range(count):
        t = d * (i + 1) / (count + 1)
        f = out_dir / f"{prefix}_{i}.jpg"
        run(["-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-q:v", "3", f])
        if f.exists():
            frames.append(f)
    return frames
