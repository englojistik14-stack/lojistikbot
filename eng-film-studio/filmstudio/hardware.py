"""Hardware & software capability analysis (Stage 1)."""
from __future__ import annotations

import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path

from .config import ROOT


def _run(cmd: list[str], timeout: int = 10) -> str:
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _ram_gb() -> float | None:
    try:
        if sys.platform.startswith("linux"):
            for line in Path("/proc/meminfo").read_text().splitlines():
                if line.startswith("MemTotal"):
                    return round(int(line.split()[1]) / 1024 / 1024, 1)
        if sys.platform == "darwin":
            return round(int(_run(["sysctl", "-n", "hw.memsize"])) / 1024**3, 1)
        if sys.platform == "win32":
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            m = MS()
            m.dwLength = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
            return round(m.ullTotalPhys / 1024**3, 1)
    except Exception:  # noqa: BLE001 - best effort probe
        return None
    return None


def _gpus() -> list[dict]:
    gpus = []
    out = _run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"])
    for line in out.splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) >= 2:
            gpus.append({"vendor": "nvidia", "name": parts[0], "vram_gb": round(float(parts[1]) / 1024, 1),
                         "driver": parts[2] if len(parts) > 2 else "", "cuda": True})
    if not gpus and sys.platform == "darwin":
        chip = _run(["sysctl", "-n", "machdep.cpu.brand_string"])
        if "Apple" in chip:
            gpus.append({"vendor": "apple", "name": chip, "vram_gb": _ram_gb(), "cuda": False, "mps": True})
    if not gpus and sys.platform == "win32":
        out = _run(["powershell", "-NoProfile", "-Command",
                    "Get-CimInstance Win32_VideoController | ForEach-Object { $_.Name + '|' + $_.AdapterRAM }"])
        for line in out.splitlines():
            if "|" in line:
                name, ram = line.split("|", 1)
                try:
                    vram = round(int(ram) / 1024**3, 1)
                except ValueError:
                    vram = None
                gpus.append({"vendor": "other", "name": name.strip(), "vram_gb": vram, "cuda": False,
                             "note": "Win32 AdapterRAM caps at 4 GB; real VRAM may be higher"})
    return gpus


def _version(cmd: list[str], pattern: str) -> str | None:
    if not shutil.which(cmd[0]):
        return None
    m = re.search(pattern, _run(cmd))
    return m.group(1) if m else "installed"


def _existing_video_projects() -> list[str]:
    """Look for Remotion/video projects in common folders WITHOUT modifying anything."""
    found = []
    home = Path.home()
    candidates = [home / d for d in ("Desktop", "Documents", "Projects", "projects", "dev", "code", "src")]
    for base in candidates:
        if not base.exists():
            continue
        try:
            for pkg in list(base.glob("*/package.json"))[:200]:
                try:
                    txt = pkg.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    continue
                if '"remotion"' in txt or '"@remotion/' in txt or "fluent-ffmpeg" in txt:
                    found.append(str(pkg.parent))
        except OSError:
            continue
    return found


def analyze() -> dict:
    total, used, free = shutil.disk_usage(ROOT)
    gpus = _gpus()
    best_vram = max((g.get("vram_gb") or 0 for g in gpus if g.get("cuda") or g.get("mps")), default=0)
    if best_vram >= 24:
        tier, rec = "high", ["Wan2.2 14B (fp8) via ComfyUI", "LTX-2 distilled", "FLUX.1-schnell / Qwen-Image"]
    elif best_vram >= 12:
        tier, rec = "mid", ["Wan2.2 TI2V-5B 720p", "LTX-Video 2B distilled", "SDXL / FLUX.1-schnell fp8"]
    elif best_vram >= 8:
        tier, rec = "low", ["Wan2.2 TI2V-5B GGUF Q4-Q5 (480p-704p, offloading)", "SDXL"]
    else:
        tier, rec = "none", ["No local video generation - hybrid mode: stock footage (Pexels/Pixabay/Wikimedia) "
                             "+ your own footage library + motion graphics"]
    return {
        "os": f"{platform.system()} {platform.release()}",
        "machine": platform.machine(),
        "cpu": platform.processor() or _run(["uname", "-p"]) or "unknown",
        "cpu_count": __import__("os").cpu_count(),
        "ram_gb": _ram_gb(),
        "gpus": gpus,
        "cuda": any(g.get("cuda") for g in gpus),
        "disk_free_gb": round(free / 1024**3, 1),
        "python": platform.python_version(),
        "node": _version(["node", "--version"], r"v?([\d.]+)"),
        "ffmpeg": _version(["ffmpeg", "-version"], r"ffmpeg version (\S+)"),
        "espeak_ng": bool(shutil.which("espeak-ng")),
        "existing_video_projects": _existing_video_projects(),
        "generation_tier": tier,
        "recommended_local_models": rec,
    }


if __name__ == "__main__":
    import json
    print(json.dumps(analyze(), indent=2))
