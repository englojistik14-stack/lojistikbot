"""KARAKTER KALİTE KONTROLÜ — FATIH_01

Karakteri nötr stüdyoda kurar ve 1024 px'te render eder:
  önden (0°), 45°, profil (90°) + ifade testleri (konuşma A/O/M, göz kırpma, gülümseme, kaş çatma).
Kullanım: .venv/bin/python qa/character_qa.py <çıktı_klasörü> [--views front,q45,profile] [--expr] [--res 1024] [--samples 64]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
from mathutils import Vector

from filmstudio import core, face, human, materials as M, skin_detail, wardrobe

FATIH_01 = face.HeadParams(
    nose_proj=0.033, nose_hook=0.004, nose_w=0.0182, jaw_w=1.03, cheek=0.0062, brow=0.0058,
    skin=(0.4, 0.25, 0.16), iris=(0.04, 0.022, 0.01),
)


def build_character(origin=Vector((0, 0, 1.62)), params=FATIH_01, hair_quality=1.0):
    root = bpy.data.objects.new("FATIH_head_root", None)
    bpy.context.collection.objects.link(root)
    root.location = origin
    head, H, eyes = face.build_head("FATIH_head", params)
    head.parent = root
    skin = head.data.materials[0]
    skin_detail.apply_to_skin(skin, params)
    eye_objs = face.build_eyes(head, H, eyes, root)
    mouth = face.build_mouth(H, root)
    for e in face.build_ears(H, root, skin):
        a = e.data.color_attributes["skin_tint"]
        for d in a.data:
            d.color = (1.02, 0.8, 0.76, 1)  # kulaklar daha kanlı/kırmızımsı
    for o in wardrobe.wound_turban():
        o.parent = root
    hq = hair_quality
    human.add_hair(head, "beard", "Beard", length_group="beard_len", kink=0.0007, count=int(11000 * hq), length=0.018, children=8, align=(0, -0.12, -1.0), normal=0.45, clump=0.55, rough=0.0018, radius=0.0001, melanin=params.hair_melanin)
    human.add_hair(head, "beard", "BeardFill", count=int(5000 * hq), length=0.012, children=6, align=(0, -0.5, -1.0), normal=0.35, clump=0.5, rough=0.0012, radius=0.0001, melanin=params.hair_melanin)
    human.add_hair(head, "moustache", "Moustache", count=int(1800 * hq), length=0.011, children=8, align=(0, 0.1, -1.0), normal=0.35, clump=0.55, rough=0.001, radius=0.00009, melanin=params.hair_melanin)
    human.add_hair(head, "sideburn", "Sideburn", count=int(1200 * hq), length=0.012, children=6, align=(0, 0.3, -1.0), normal=0.4, clump=0.35, radius=0.00007, melanin=params.hair_melanin)
    human.add_hair(head, "brow_L", "BrowL", count=int(700 * hq), length=0.0075, children=5, align=(1.0, 0, 0.35), normal=0.3, clump=0.15, rough=0.0004, radius=0.000055, melanin=params.hair_melanin)
    human.add_hair(head, "brow_R", "BrowR", count=int(700 * hq), length=0.0075, children=5, align=(-1.0, 0, 0.35), normal=0.3, clump=0.15, rough=0.0004, radius=0.000055, melanin=params.hair_melanin)
    human.add_hair(head, "lash_L", "LashL", count=int(190 * hq), length=0.0085, children=2, align=(0.25, -1.0, 0.55), normal=0.3, clump=0.55, rough=0.0003, radius=0.00006, melanin=1.0)
    human.add_hair(head, "lash_R", "LashR", count=int(190 * hq), length=0.0085, children=2, align=(-0.25, -1.0, 0.55), normal=0.3, clump=0.55, rough=0.0003, radius=0.00006, melanin=1.0)
    nk = wardrobe.neck_v2(skin)
    nk.parent = root
    body = wardrobe.kaftan()
    body.parent = root
    return root, head, H, eye_objs, mouth


def studio(target):
    core.world(color=(0.018, 0.018, 0.02))
    bpy.ops.mesh.primitive_plane_add(size=6, location=(0, 1.2, 1.5), rotation=(math.radians(90), 0, 0))
    bg = bpy.context.object
    m = M.NB("Backdrop")
    m.bsdf(**{"Base Color": (0.06, 0.055, 0.05, 1), "Roughness": 0.9})
    bg.data.materials.append(m.mat)
    lights = [((-0.75, -0.9, 1.95), 60, 0.9, (1.0, 0.86, 0.72)),  # anahtar (sıcak, 45° üst-sol)
              ((0.9, -0.7, 1.6), 8, 1.2, (0.85, 0.9, 1.0)),       # dolgu
              ((0.5, 0.75, 1.95), 90, 0.5, (0.8, 0.88, 1.0)),       # kenar (sağ arka)
              ((-0.6, 0.7, 1.8), 50, 0.5, (1.0, 0.9, 0.8))]          # kenar (sol arka)
    for loc, e, size, col in lights:
        bpy.ops.object.light_add(type="AREA", location=loc)
        L = bpy.context.object
        L.data.energy, L.data.size, L.data.color = e, size, col
        core.look_at(L, target)


VIEWS = {"front": 0, "q45": 45, "profile": 90}


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    views = sys.argv[sys.argv.index("--views") + 1].split(",") if "--views" in sys.argv else list(VIEWS)
    res = int(sys.argv[sys.argv.index("--res") + 1]) if "--res" in sys.argv else 1024
    samples = int(sys.argv[sys.argv.index("--samples") + 1]) if "--samples" in sys.argv else 64
    core.reset_scene()
    s = core.setup_render(core.RenderSpec(quality="final"))
    s.render.resolution_x = s.render.resolution_y = res
    s.cycles.samples = samples
    s.render.use_motion_blur = False
    origin = Vector((0, 0, 1.62))
    root, head, H, eyes, mouth = build_character(origin)
    tgt = origin + Vector((0, -0.02, -0.005))
    studio(tgt)
    cd = bpy.data.cameras.new("qa")
    cam = bpy.data.objects.new("qa", cd)
    bpy.context.collection.objects.link(cam)
    s.camera = cam
    cd.lens = 85
    cd.dof.use_dof = True
    cd.dof.aperture_fstop = 5.6
    dist = 0.62
    keys = head.data.shape_keys.key_blocks

    def shoot(name, ang, z_off=0.0):
        a = math.radians(ang)
        cam.location = tgt + Vector((-math.sin(a) * dist, -math.cos(a) * dist, 0.02 + z_off))
        core.look_at(cam, tgt)
        cd.dof.focus_distance = (cam.location - (origin + Vector((-0.031 * (1 if ang >= 0 else -1), -0.08, 0.02)))).length
        s.render.filepath = os.path.join(out, f"{name}.png")
        bpy.ops.render.render(write_still=True)

    for v in views:
        shoot(v, VIEWS[v])
    if "--macro" in sys.argv:
        cd.lens, cd.dof.aperture_fstop = 100, 8.0
        eyeL = origin + Vector((0.034, -0.085, 0.008))
        cam.location = eyeL + Vector((-0.06, -0.2, 0.01))
        core.look_at(cam, eyeL)
        cd.dof.focus_distance = (cam.location - eyeL).length
        s.render.filepath = os.path.join(out, "macro_eye_cheek.png")
        bpy.ops.render.render(write_still=True)
        cd.lens, cd.dof.aperture_fstop = 85, 5.6
    if "--expr" in sys.argv:
        tests = {"expr_A": {"jaw_open": 0.8, "lips_wide": 0.2}, "expr_O": {"jaw_open": 0.45, "lips_round": 0.9},
                 "expr_M": {"lips_press": 1.0}, "expr_blink": {"blink_L": 1.0, "blink_R": 1.0},
                 "expr_smile": {"smile_L": 0.9, "smile_R": 0.9, "lips_wide": 0.3}, "expr_frown": {"brow_frown": 1.0}}
        for name, w in tests.items():
            for k in keys[1:]:
                k.value = 0
            for k, val in w.items():
                keys[k].value = val
            mouth["teeth_lower"].rotation_euler.x = math.radians(15) * 0.6 * w.get("jaw_open", 0)
            shoot(name, 20)


main()
