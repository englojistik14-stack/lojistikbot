"""Hazır karakter kurulumları. FATIH_01 — QA geçiş 10 sürümü."""
from __future__ import annotations

import bpy
from mathutils import Vector

from . import face, human, skin_detail, wardrobe

FATIH_01 = face.HeadParams(
    nose_proj=0.033, nose_hook=0.004, nose_w=0.0182, jaw_w=1.03, cheek=0.0062, brow=0.0058,
    skin=(0.4, 0.25, 0.16), iris=(0.04, 0.022, 0.01),
)


def fatih(head_origin=Vector((0, 0, 1.62)), hair_quality=1.0, with_body=True):
    """Baş grubu (head_root altında) + ayrı boyun/gövde döndürür; iskelete bağlamaya hazır."""
    p = FATIH_01
    root = bpy.data.objects.new("FATIH_head_root", None)
    bpy.context.collection.objects.link(root)
    root.location = head_origin
    head, H, eyes = face.build_head("FATIH_head", p)
    head.parent = root
    skin = head.data.materials[0]
    skin_detail.apply_to_skin(skin, p)
    eye_objs = face.build_eyes(head, H, eyes, root)
    mouth = face.build_mouth(H, root)
    for e in face.build_ears(H, root, skin):
        for d in e.data.color_attributes["skin_tint"].data:
            d.color = (1.02, 0.8, 0.76, 1)
    for o in wardrobe.wound_turban():
        o.parent = root
    hq, mel = hair_quality, p.hair_melanin
    A = human.add_hair
    A(head, "beard", "Beard", length_group="beard_len", kink=0.0007, count=int(11000 * hq), length=0.018, children=8, align=(0, -0.12, -1.0), normal=0.45, clump=0.55, rough=0.0018, radius=0.0001, melanin=mel)
    A(head, "beard", "BeardFill", count=int(5000 * hq), length=0.012, children=6, align=(0, -0.5, -1.0), normal=0.35, clump=0.5, rough=0.0012, radius=0.0001, melanin=mel)
    A(head, "moustache", "Moustache", count=int(1800 * hq), length=0.011, children=8, align=(0, 0.1, -1.0), normal=0.35, clump=0.55, rough=0.001, radius=0.00009, melanin=mel)
    A(head, "sideburn", "Sideburn", count=int(1200 * hq), length=0.012, children=6, align=(0, 0.3, -1.0), normal=0.4, clump=0.35, radius=0.00007, melanin=mel)
    A(head, "brow_L", "BrowL", count=int(700 * hq), length=0.0075, children=5, align=(1.0, 0, 0.35), normal=0.3, clump=0.15, rough=0.0004, radius=0.000055, melanin=mel)
    A(head, "brow_R", "BrowR", count=int(700 * hq), length=0.0075, children=5, align=(-1.0, 0, 0.35), normal=0.3, clump=0.15, rough=0.0004, radius=0.000055, melanin=mel)
    A(head, "lash_L", "LashL", count=int(190 * hq), length=0.0085, children=2, align=(0.25, -1.0, 0.55), normal=0.3, clump=0.55, rough=0.0003, radius=0.00006, melanin=1.0)
    A(head, "lash_R", "LashR", count=int(190 * hq), length=0.0085, children=2, align=(-0.25, -1.0, 0.55), normal=0.3, clump=0.55, rough=0.0003, radius=0.00006, melanin=1.0)
    out = {"root": root, "head": head, "H": H, "eyes": eye_objs, "mouth": mouth, "skin": skin}
    if with_body:
        nk = wardrobe.neck_v2(skin)
        nk.location = head_origin
        body = wardrobe.kaftan()
        body.location = head_origin
        out.update(neck=nk, body=body)
    return out
