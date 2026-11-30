"""SAHNE: Fatih Sultan Mehmet mumlarla aydınlatılmış otağda harita inceler (5 sn, 24 fps).

Çalıştırma:  .venv/bin/python -m filmstudio render scenes/otag_fatih.py --quality preview
"""
import math

import bpy
from mathutils import Vector

from filmstudio import camera, core, human, props, wardrobe

FPS = 24
FRAMES = 120
LINE = "Korku, bir hükümdarın en büyük düşmanıdır."
LINE_START, LINE_DUR = 0.8, 3.6

FATIH_01 = human.FaceParams(
    nose_length=0.034, nose_hook=0.006, nose_width=0.017, jaw_width=0.86, cheekbone=0.008, brow=0.008,
    skin_tone=(0.49, 0.31, 0.22), iris=(0.06, 0.03, 0.012), beard_len=0.015,
)


def build(spec: core.RenderSpec):
    core.reset_scene()
    core.setup_render(spec)
    core.world(color=(0.003, 0.003, 0.005))

    # --- çevre
    props.tent()
    props.kilim_floor()
    props.table(center=(0, -0.15, 0), size=(1.5, 0.85))
    props.map_on_table(z=0.952, center=(-0.05, -0.14))
    cands = [((-0.58, -0.38, 0.95), 0.17, 0), ((-0.42, 0.12, 0.95), 0.11, 1), ((-0.25, 0.2, 0.95), 0.2, 2),
             ((0.52, -0.3, 0.95), 0.14, 3), ((0.6, 0.15, 0.95), 0.2, 4), ((0.35, 0.22, 0.95), 0.09, 5)]
    for loc, h, sd in cands:
        props.candle(loc, height=h, seed=sd, power=5.5)
    props.lantern((-1.6, 1.8, 2.1), power=10)
    props.lantern((1.8, 1.4, 2.0), power=8)
    props.haze_volume(center=(0, 0.2, 1.3), size=(4.5, 4.5, 2.6), density=0.01)
    # soğuk dolgu ışığı (otağ kapısından ay ışığı) — hafif kenar ayrımı
    bpy.ops.object.light_add(type="AREA", location=(1.4, 1.6, 2.2))
    rim = bpy.context.object
    rim.data.energy = 18
    rim.data.size = 1.2
    rim.data.color = (0.55, 0.65, 1.0)
    core.look_at(rim, (0, 0.35, 1.6))

    # --- FATIH_01
    head_c = Vector((0, 0.36, 1.62))
    rig = human.build_upper_rig("FATIH_rig", Vector((0, 0, 0)), head_c.z)
    rig.arm.location = (0, head_c.y, 0)
    head_root = bpy.data.objects.new("head_root", None)
    bpy.context.collection.objects.link(head_root)
    head_root.location = head_c
    head = human.build_head("FATIH_head", FATIH_01)
    head.parent = head_root
    skin = head.data.materials[0]
    eyes, lids = human.build_eyes(head, FATIH_01, head_root)
    for o in eyes + lids:
        o.location += Vector((0, 0, 0))
    mouth = human.build_mouth_interior(head, FATIH_01, head_root)
    human.build_ears(FATIH_01, head_root, skin)
    tb, cap = wardrobe.turban(center=(0, 0.01, 0.066), size=(0.104, 0.118, 0.074))
    for o in (tb, cap):
        o.parent = head_root
    # saç / sakal / kaşlar (kısa koyu sakal)
    human.add_hair(head, "beard", "Beard", count=4200, length=FATIH_01.beard_len, children=10, align=(0, 0.0, -0.9), normal=0.45, clump=0.35)
    human.add_hair(head, "moustache", "Moustache", count=900, length=0.011, children=8, align=(0, 0, -0.8), normal=0.3, clump=0.3)
    human.add_hair(head, "brow_L", "BrowL", count=260, length=0.007, children=6, align=(0.7, 0, 0.2), normal=0.25, clump=0.1, radius=0.00006)
    human.add_hair(head, "brow_R", "BrowR", count=260, length=0.007, children=6, align=(-0.7, 0, 0.2), normal=0.25, clump=0.1, radius=0.00006)
    human.parent_to_bone(head_root, rig.arm, "head")
    nk = wardrobe.neck(skin)
    nk.location = (0, head_c.y + 0.018, head_c.z - 0.115)
    human.parent_to_bone(nk, rig.arm, "neck")
    body = wardrobe.kaftan()
    body.location = (0, head_c.y, head_c.z)
    human.parent_to_bone(body, rig.arm, "chest")

    # --- performans: haritaya eğik baş → yavaşça kalkan bakış, nefes, göz kırpma, dudak senkronu
    pb = rig.arm.pose.bones
    for b in pb.values():
        b.rotation_mode = "XYZ"

    def pose(f, head_x, head_z=0.0, neck_x=0.0, chest_x=0.0):
        pb["head"].rotation_euler = (math.radians(head_x), 0, math.radians(head_z))
        pb["neck"].rotation_euler = (math.radians(neck_x), 0, 0)
        pb["chest"].rotation_euler = (math.radians(chest_x), 0, 0)
        for n in ("head", "neck", "chest"):
            pb[n].keyframe_insert("rotation_euler", frame=f)

    pose(1, 24, -4, 10, 6)
    pose(16, 23, -3, 9.5, 6)
    pose(52, 6, 3, 3, 3)
    pose(80, 2, 5, 1, 2.5)
    pose(120, 3, 6, 1, 2.5)
    # nefes (göğüs kemiği ölçeği)
    for f in range(1, FRAMES + 1, 6):
        s = 1 + 0.006 * math.sin(f / FPS * 2 * math.pi / 3.8)
        pb["chest"].scale = (s, s, 1 + (s - 1) * 0.5)
        pb["chest"].keyframe_insert("scale", frame=f)
    # gözler: önce haritaya, sonra kameraya
    for e in eyes:
        e.rotation_mode = "XYZ"
        for f, ex in ((1, 14), (22, 14), (46, -2), (120, -3)):
            e.rotation_euler = (math.radians(ex), 0, 0)
            e.keyframe_insert("rotation_euler", frame=f)
    human.key_blinks(lids, [34, 92], FPS)
    track = human.viseme_track(LINE, LINE_START, LINE_DUR)
    human.key_lipsync(head, mouth.get("teeth_lower"), track, FPS)
    keys = head.data.shape_keys.key_blocks
    for f, v in ((1, 0.0), (55, 0.0), (70, 0.35), (100, 0.25), (120, 0.1)):
        keys["brow_frown"].value = v
        keys["brow_frown"].keyframe_insert("value", frame=f)

    # --- kamera: orta plan → yüz yakın çekimi (40 mm → 85 mm), sığ alan derinliği
    cam, tgt = camera.cinematic_camera()
    camera.move(cam, tgt, [
        (1, (0.42, -1.85, 1.42), (0.0, 0.15, 1.3), 40),
        (60, (0.26, -1.3, 1.52), (0.0, 0.3, 1.5), 55),
        (120, (0.13, -0.78, 1.6), (0.0, 0.3, 1.61), 85),
    ], fstop=2.0, handheld=0.002)
    # Bezier yumuşatma
    return {"head": head, "rig": rig.arm, "camera": cam}


if __name__ == "__main__":
    import sys

    q = sys.argv[sys.argv.index("--quality") + 1] if "--quality" in sys.argv else "draft"
    build(core.RenderSpec(quality=q, frames=FRAMES))
