"""Sahne, render ve çıktı yönetimi (Blender 5.x / Cycles, CPU)."""
from __future__ import annotations

import math
import os
import shutil
import subprocess
import time
from dataclasses import dataclass

import bpy

QUALITY = {
    # ad: (genişlik, yükseklik, örnek sayısı, ışık sekmesi)
    "draft": (640, 360, 12, 4),
    "preview": (1280, 720, 32, 6),
    "final": (1920, 1080, 64, 8),
    "uhd": (3840, 2160, 64, 8),
}


@dataclass
class RenderSpec:
    quality: str = "preview"
    fps: int = 24
    frames: int = 120
    out_dir: str = "out/frames"
    film_grain: float = 0.06


def reset_scene() -> bpy.types.Scene:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def setup_render(spec: RenderSpec) -> bpy.types.Scene:
    s = bpy.context.scene
    w, h, samples, bounces = QUALITY[spec.quality]
    s.render.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = 0.02
    s.cycles.use_denoising = True
    try:
        s.cycles.denoiser = "OPENIMAGEDENOISE"
    except TypeError:
        pass
    s.cycles.max_bounces = bounces
    s.cycles.diffuse_bounces = 3
    s.cycles.glossy_bounces = 3
    s.cycles.transmission_bounces = 6
    s.cycles.volume_bounces = 1
    s.cycles.transparent_max_bounces = 16
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    s.cycles.blur_glossy = 1.0
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.fps = spec.fps
    s.frame_start, s.frame_end = 1, spec.frames
    s.render.use_motion_blur = True
    s.render.motion_blur_shutter = 0.5
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_depth = "8"
    s.render.use_persistent_data = True
    s.render.threads_mode = "AUTO"
    s.view_settings.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            s.view_settings.look = look
            break
        except TypeError:
            continue
    s.render.film_transparent = False
    try:
        s.cycles_curves.shape = "THICK"
    except AttributeError:
        pass
    return s


def world(color=(0.004, 0.004, 0.006), strength=1.0):
    w = bpy.data.worlds.new("World")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*color, 1)
    bg.inputs["Strength"].default_value = strength
    return w


def render_frames(spec: RenderSpec, only: list[int] | None = None) -> str:
    s = bpy.context.scene
    os.makedirs(spec.out_dir, exist_ok=True)
    frames = only or list(range(s.frame_start, s.frame_end + 1))
    t0 = time.time()
    for i, f in enumerate(frames):
        path = os.path.join(spec.out_dir, f"f{f:04d}.png")
        if os.path.exists(path) and only is None:
            continue  # kaldığı yerden devam
        s.frame_set(f)
        s.render.filepath = path
        bpy.ops.render.render(write_still=True)
        el = time.time() - t0
        print(f"[filmstudio] kare {f} ({i + 1}/{len(frames)}) — toplam {el:.0f}s", flush=True)
    return spec.out_dir


def encode(frames_dir: str, out_mp4: str, fps: int = 24, audio: str | None = None, grain: float = 0.06, crf: int = 16):
    """PNG karelerini H.264'e kodlar; film greni + hafif vinyet ekler, varsa sesi AAC olarak bağlar."""
    vf = f"noise=alls={int(grain * 100)}:allf=t,vignette=PI/5,format=yuv420p"
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(fps), "-i", os.path.join(frames_dir, "f%04d.png")]
    if audio:
        cmd += ["-i", audio]
    cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p"]
    if audio:
        cmd += ["-c:a", "aac", "-b:a", "256k", "-shortest"]
    cmd += ["-movflags", "+faststart", out_mp4]
    subprocess.run(cmd, check=True)
    return out_mp4


def look_at(obj, target):
    from mathutils import Vector

    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


DEG = math.pi / 180
