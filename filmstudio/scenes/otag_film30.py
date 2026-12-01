"""FİLM: TUNA'NIN GÖLGESİ — Otağ (30 sn, 24 fps, 5 çekim).

Çekimler zaman çizelgesi işaretlerine bağlı kameralarla kesilir:
  S1 0–6 sn   geniş açılış (otağ girişinden masaya dolly)
  S2 6–12 sn  harita + mum makrosu
  S3 12–20 sn Fatih: orta plan → yakın çekim, başını kaldırır, konuşur (dudak senkronu)
  S4 20–26 sn profil yakın çekim, ön planda mum bokeh
  S5 26–30 sn yükselen geri çekilme (başlık kurguda eklenir)
"""
import math

import bpy
from mathutils import Vector

from filmstudio import camera, characters, core, face, human, props

FPS = 24
FRAMES = 720
HAIR_Q = 0.5
HAZE = False
LINE = "Korku, bir hükümdarın en büyük düşmanıdır."
LINE_START, LINE_DUR = 14.0, 3.6
SHOTS = [(1, 144), (145, 288), (289, 480), (481, 624), (625, 720)]


def sec(t):
    return int(round(1 + t * FPS))


def build(spec: core.RenderSpec):
    core.reset_scene()
    s = core.setup_render(spec)
    s.cycles.max_bounces = 4
    s.cycles.volume_step_rate = 4.0
    s.cycles.volume_max_steps = 64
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
    # sis hacmi CPU süresini ~%30 artırıyor; teslim render'ında kapalı (HAZE=True ile açılır)
    if HAZE:
        props.haze_volume(center=(0, 0.2, 1.3), size=(4.5, 4.5, 2.6), density=0.008)
    bpy.ops.object.light_add(type="AREA", location=(1.4, 1.6, 2.2))
    rim = bpy.context.object
    rim.data.energy, rim.data.size, rim.data.color = 18, 1.2, (0.55, 0.65, 1.0)
    core.look_at(rim, (0, 0.35, 1.6))
    # profil çekimi için ön plan mumu (sadece S4'te görünür)
    fg = props.candle((-0.42, -0.25, 1.38), height=0.12, holder=False, seed=9, power=2.5)

    # --- FATIH_01
    head_c = Vector((0, 0.36, 1.62))
    rig = human.build_upper_rig("FATIH_rig", Vector((0, 0, 0)), head_c.z)
    rig.arm.location = (0, head_c.y, 0)
    ch = characters.fatih(head_c, hair_quality=HAIR_Q)
    head, eyes, mouth = ch["head"], ch["eyes"], ch["mouth"]
    human.parent_to_bone(ch["root"], rig.arm, "head")
    human.parent_to_bone(ch["neck"], rig.arm, "neck")
    human.parent_to_bone(ch["body"], rig.arm, "chest")

    # --- performans
    pb = rig.arm.pose.bones
    for b in pb.values():
        b.rotation_mode = "XYZ"

    def pose(t, head_x, head_z=0.0, neck_x=0.0, chest_x=0.0):
        f = sec(t)
        pb["head"].rotation_euler = (math.radians(head_x), 0, math.radians(head_z))
        pb["neck"].rotation_euler = (math.radians(neck_x), 0, 0)
        pb["chest"].rotation_euler = (math.radians(chest_x), 0, 0)
        for n in ("head", "neck", "chest"):
            pb[n].keyframe_insert("rotation_euler", frame=f)

    # haritaya eğik (0–12.8 sn) → başını kaldırır (12.8–14) → konuşur → ufka döner (20–26) → sabit
    pose(0, 24, -6, 10, 6)
    pose(4, 25, -2, 10, 6)
    pose(8, 23, 4, 9.5, 6)
    pose(12.6, 24, 1, 10, 6)
    pose(14.0, 5, 3, 3, 3)
    pose(17.8, 2, 5, 1, 2.5)
    pose(20.0, 3, 6, 1, 2.5)
    pose(22.5, 0, -14, 0, 2)
    pose(26.0, -2, -18, 0, 2)
    pose(30.0, -1, -18, 0, 2)
    for f in range(1, FRAMES + 1, 8):
        sc = 1 + 0.006 * math.sin(f / FPS * 2 * math.pi / 3.8)
        pb["chest"].scale = (sc, sc, 1 + (sc - 1) * 0.5)
        pb["chest"].keyframe_insert("scale", frame=f)
    for e in eyes:
        e.rotation_mode = "XYZ"
        for t, ex, ez in ((0, 14, 0), (6, 14, 4), (10, 15, -6), (12.8, 14, 0), (13.8, -2, 0), (20, -3, 0), (22.5, -1, -8), (30, -1, -10)):
            e.rotation_euler = (math.radians(ex), 0, math.radians(ez))
            e.keyframe_insert("rotation_euler", frame=sec(t))
    face.key_blinks(head, [sec(t) for t in (3.1, 9.4, 13.2, 18.6, 23.1, 27.8)])
    human.key_lipsync(head, mouth.get("teeth_lower"), human.viseme_track(LINE, LINE_START, LINE_DUR), FPS)
    keys = head.data.shape_keys.key_blocks
    for t, v in ((0, 0.15), (12.5, 0.2), (14.5, 0.0), (17.8, 0.35), (20, 0.25), (22.5, 0.55), (30, 0.5)):
        keys["brow_frown"].value = v
        keys["brow_frown"].keyframe_insert("value", frame=sec(t))

    # --- kameralar (her çekim ayrı kamera + işaret)
    cams = []

    def shot(name, keys_, fstop, handheld=0.0015):
        cam, tgt = camera.cinematic_camera(name)
        camera.move(cam, tgt, keys_, fstop=fstop, handheld=handheld)
        cams.append(cam)
        return cam

    c1 = shot("S1", [(1, (0.9, -3.0, 1.75), (0.0, 0.1, 1.25), 24), (144, (0.45, -1.9, 1.5), (0.0, 0.2, 1.3), 35)], 4.0)
    c2 = shot("S2", [(145, (-0.75, -0.55, 1.12), (-0.25, -0.1, 0.96), 50), (288, (0.25, -0.7, 1.08), (0.2, -0.05, 0.97), 50)], 2.8, 0.001)
    c3 = shot("S3", [(289, (0.42, -1.85, 1.42), (0.0, 0.15, 1.3), 40), (380, (0.26, -1.3, 1.52), (0.0, 0.3, 1.52), 55), (480, (0.12, -0.8, 1.6), (0.0, 0.32, 1.62), 85)], 2.0)
    c4 = shot("S4", [(481, (-0.78, -0.42, 1.58), (0.0, 0.3, 1.61), 85), (624, (-0.62, -0.62, 1.6), (0.0, 0.3, 1.62), 85)], 1.8)
    c5 = shot("S5", [(625, (0.3, -1.4, 1.6), (0.0, 0.2, 1.3), 35), (720, (0.8, -2.9, 2.3), (0.0, 0.1, 1.1), 28)], 4.0, 0.0008)
    for cam, (a, _) in zip(cams, SHOTS):
        m = s.timeline_markers.new(cam.name, frame=a)
        m.camera = cam
    s.camera = c1
    # ön plan mumu yalnızca S4'te görünür
    for o in fg:
        for f, hide in ((1, True), (481, False), (625, True)):
            o.hide_render = hide
            o.keyframe_insert("hide_render", frame=f)
    return {"head": head, "rig": rig.arm, "cameras": cams}
