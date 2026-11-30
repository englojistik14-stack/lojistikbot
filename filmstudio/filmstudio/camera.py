"""Sinematik kamera: anahtar karelerle dolly/zoom, alan derinliği (DOF), el kamerası titreşimi."""
from __future__ import annotations

import bpy
from mathutils import Vector

from .props import _noise_fcurve


def cinematic_camera(name="CAM", sensor=36.0):
    cd = bpy.data.cameras.new(name)
    cd.sensor_width = sensor
    cam = bpy.data.objects.new(name, cd)
    bpy.context.collection.objects.link(cam)
    bpy.context.scene.camera = cam
    target = bpy.data.objects.new(f"{name}_target", None)
    bpy.context.collection.objects.link(target)
    tr = cam.constraints.new("TRACK_TO")
    tr.target = target
    tr.track_axis = "TRACK_NEGATIVE_Z"
    tr.up_axis = "UP_Y"
    cd.dof.use_dof = True
    cd.dof.focus_object = target
    return cam, target


def move(cam, target, keys, fstop=2.0, handheld=0.0):
    """keys: [(kare, kamera_konumu, hedef_konumu, odak_uzaklığı_mm), ...] — Bezier ile yumuşak geçiş."""
    cam.data.dof.aperture_fstop = fstop
    for f, cpos, tpos, lens in keys:
        cam.location = Vector(cpos)
        target.location = Vector(tpos)
        cam.data.lens = lens
        cam.keyframe_insert("location", frame=f)
        target.keyframe_insert("location", frame=f)
        cam.data.keyframe_insert("lens", frame=f)
    if handheld > 0:
        for i, ph in enumerate((11.0, 37.0, 73.0)):
            _noise_fcurve(cam, "location", strength=handheld, scale=28.0, phase=ph, index=i)
