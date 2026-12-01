"""Prosedürel insan: anatomik baş, gözler, göz kapakları, dişler, saç/sakal, yüz mimikleri, iskelet ve dudak senkronu.

Koordinatlar metre; yüz -Y yönüne bakar. Baş merkezi (0,0,0) yerel uzayda kurulur, sonra iskelete bağlanır.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import materials as M


def _g(x, z, cx, cz, sx, sz):
    return math.exp(-(((x - cx) / sx) ** 2) - (((z - cz) / sz) ** 2))


def _smooth(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


@dataclass
class FaceParams:
    rx: float = 0.074
    ry: float = 0.097
    rz: float = 0.118
    nose_length: float = 0.030  # belirgin burun
    nose_width: float = 0.016
    nose_hook: float = 0.004  # kemerli burun
    jaw_width: float = 0.72
    cheekbone: float = 0.006
    brow: float = 0.0065
    lip_full: float = 0.0065
    eye_x: float = 0.032
    eye_z: float = 0.018
    mouth_z: float = -0.057
    skin_tone: tuple = (0.50, 0.32, 0.23)
    iris: tuple = (0.07, 0.035, 0.015)  # koyu kahverengi
    beard_len: float = 0.016
    hair_melanin: float = 0.95


def _face_point(x, y, z, p: FaceParams):
    """Elipsoid üzerindeki noktayı anatomik özelliklerle biçimlendirir."""
    front = max(0.0, -y / p.ry)
    fw = front**1.5
    side = 1 if x >= 0 else -1
    ax = abs(x)
    # yüz düzlemi: önden hafif yassılaşma
    y *= 1 - 0.07 * fw
    # çene ve alt yüz daralması
    low = _smooth(0.0, -0.11, z)
    x *= 1 - (1 - p.jaw_width) * low
    # şakaklar
    x -= side * 0.004 * _g(ax, z, 0.065, 0.045, 0.02, 0.03)
    # elmacık kemikleri
    y -= p.cheekbone * fw * _g(ax, z, 0.047, 0.0, 0.02, 0.015)
    x += side * 0.003 * _g(ax, z, 0.055, 0.0, 0.02, 0.02)
    # göz çukurları + kaş kemeri + üst kapak kıvrımı
    y += 0.0115 * fw * _g(ax, z, p.eye_x, p.eye_z, 0.017, 0.012)
    y -= p.brow * fw * _g(ax, z, 0.03, p.eye_z + 0.021, 0.026, 0.008)
    # burun kökü, sırtı ve ucu
    if -0.045 < z < p.eye_z + 0.012:
        t = (p.eye_z + 0.012 - z) / (p.eye_z + 0.012 + 0.035)  # 0 kök → 1 uç
        prof = p.nose_length * (0.12 + 0.88 * t**1.3) + p.nose_hook * math.sin(math.pi * min(1, t * 1.2))
        if z < -0.03:
            prof *= max(0.0, 1 - (-0.03 - z) / 0.012) ** 1.5
        width = 0.009 + (p.nose_width - 0.009) * t ** 0.7
        y -= prof * fw * math.exp(-((x / width) ** 2))
    # burun kanatları
    y -= 0.008 * fw * _g(ax, z, 0.016, -0.031, 0.008, 0.007)
    # dudak üstü (philtrum), üst ve alt dudak, ağız çizgisi
    y -= 0.005 * fw * _g(ax, z, 0.0, p.mouth_z + 0.012, 0.012, 0.01)
    y -= p.lip_full * fw * _g(ax, z, 0.0, p.mouth_z + 0.004, 0.022, 0.0045)
    y -= p.lip_full * 1.1 * fw * _g(ax, z, 0.0, p.mouth_z - 0.006, 0.02, 0.005)
    y += 0.003 * fw * _g(ax, z, 0.026, p.mouth_z, 0.006, 0.006)
    # çene ucu
    y -= 0.011 * fw * _g(ax, z, 0.0, -0.097, 0.022, 0.016)
    return x, y, z


def build_head(name: str, p: FaceParams):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=144, v_segments=128, radius=1.0)
    for v in bm.verts:
        d = v.co.normalized()
        v.co = Vector(_face_point(d.x * p.rx, d.y * p.ry, d.z * p.rz, p))
    # ağız yarığı: dudak çizgisindeki tek yüz sırasını aç
    slit = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.y < -p.ry * 0.6 and abs(c.x) < 0.021 * (1 - (abs(c.x) / 0.03) ** 4) and abs(c.z - p.mouth_z) < 0.0017:
            slit.append(f)
    bmesh.ops.delete(bm, geom=slit, context="FACES_ONLY")
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)

    # cilt tonu varyasyonu (kızarıklık, göz altı, dudaklar, sakal gölgesi)
    attr = me.color_attributes.new("skin_tint", "FLOAT_COLOR", "POINT")
    for i, v in enumerate(me.vertices):
        x, y, z = v.co
        ax = abs(x)
        r, g, b = 1.0, 1.0, 1.0
        red = 0.5 * _g(ax, z, 0.04, -0.01, 0.02, 0.02) + 0.6 * _g(ax, z, 0.0, -0.02, 0.012, 0.02) + 0.2 * _g(ax, z, 0.07, 0.0, 0.01, 0.02)
        r, g, b = r + 0.06 * red, g - 0.12 * red, b - 0.1 * red
        lip = _g(ax, z, 0.0, p.mouth_z, 0.022, 0.009)
        r, g, b = r - 0.05 * lip, g - 0.28 * lip, b - 0.22 * lip
        under = _g(ax, z, p.eye_x, p.eye_z - 0.014, 0.014, 0.006)
        r, g, b = r - 0.12 * under, g - 0.15 * under, b - 0.08 * under
        stub = _smooth(-0.03, -0.06, z) * (1 if y < 0 else 0.4)
        r, g, b = r - 0.15 * stub, g - 0.15 * stub, b - 0.12 * stub
        attr.data[i].color = (r, g, b, 1)

    sub = ob.modifiers.new("Subsurf", "SUBSURF")
    sub.levels, sub.render_levels = 1, 2
    ob.data.materials.append(M.skin(f"{name}_skin", p.skin_tone))
    _vertex_groups(ob, p)
    _shape_keys(ob, p)
    return ob


def _vertex_groups(ob, p: FaceParams):
    me = ob.data
    groups = {k: ob.vertex_groups.new(name=k) for k in ("beard", "moustache", "brow_L", "brow_R", "scalp")}
    for v in me.vertices:
        x, y, z = v.co
        ax = abs(x)
        front = -y / p.ry
        # sakal: çene, yanaklar ve favoriler — dudaklar hariç
        w = _smooth(-0.025, -0.05, z) * (1 if front > -0.35 else 0)
        w = max(w, _smooth(0.045, 0.06, ax) * _smooth(0.02, -0.01, z) * (1 if -0.2 < front < 0.7 else 0))
        lips = _g(ax, z, 0.0, p.mouth_z, 0.024, 0.009)
        w *= 1 - min(1, lips * 1.6)
        w *= 1 - _g(ax, z, 0.0, p.mouth_z - 0.016, 0.009, 0.005) * 0.6
        if w > 0.02:
            groups["beard"].add([v.index], w, "REPLACE")
        mw = _g(ax, z, 0.012, p.mouth_z + 0.011, 0.02, 0.0045) * (1 if front > 0.6 else 0)
        if mw > 0.05:
            groups["moustache"].add([v.index], mw, "REPLACE")
        bw = _g(ax, z, 0.031, p.eye_z + 0.02, 0.016, 0.0035) * (1 if front > 0.5 else 0)
        if bw > 0.1:
            groups["brow_L" if x > 0 else "brow_R"].add([v.index], bw, "REPLACE")
        if z > 0.06 or (front < -0.2 and z > -0.02):
            groups["scalp"].add([v.index], 1.0, "REPLACE")


JAW_PIVOT = Vector((0.0, 0.008, -0.03))


def _shape_keys(ob, p: FaceParams):
    me = ob.data
    ob.shape_key_add(name="Basis")
    base = [v.co.copy() for v in me.vertices]

    def key(name, fn):
        k = ob.shape_key_add(name=name, from_mix=False)
        for i, co in enumerate(base):
            k.data[i].co = fn(co.copy())
        return k

    def mouth_w(co, sx=0.032, sz=0.02):
        return _g(abs(co.x), co.z, 0.0, p.mouth_z, sx, sz) * (1 if co.y < -p.ry * 0.4 else 0)

    def jaw(co):
        w = _smooth(p.mouth_z + 0.001, p.mouth_z - 0.012, co.z) * _smooth(0.075, 0.03, abs(co.x)) * (1 if co.y < 0.02 else 0.3)
        rot = Matrix.Rotation(math.radians(14) * w, 3, "X")
        return JAW_PIVOT + rot @ (co - JAW_PIVOT)

    key("jaw_open", jaw)

    def rnd(co):
        w = mouth_w(co)
        co.x *= 1 - 0.32 * w
        co.y -= 0.006 * w
        return co

    key("lips_round", rnd)

    def wide(co):
        w = mouth_w(co, 0.04, 0.016)
        co.x *= 1 + 0.16 * w
        co.y += 0.002 * w
        return co

    key("lips_wide", wide)

    def press(co):
        w = mouth_w(co, 0.03, 0.006)
        co.z += (-0.0016 if co.z > p.mouth_z else 0.0016) * w
        co.y -= 0.001 * w
        return co

    key("lips_press", press)

    def brow(co):
        w = _g(abs(co.x), co.z, 0.03, p.eye_z + 0.022, 0.03, 0.012) * (1 if co.y < 0 else 0)
        co.z += 0.004 * w
        return co

    key("brow_raise", brow)

    def frown(co):
        w = _g(abs(co.x), co.z, 0.014, p.eye_z + 0.018, 0.014, 0.01) * (1 if co.y < 0 else 0)
        co.z -= 0.0025 * w
        co.x *= 1 - 0.08 * w
        return co

    key("brow_frown", frown)


def ensure_tint(ob, color=(1.0, 1.0, 1.0)):
    """Cilt malzemesi 'skin_tint' köşe rengini çarpar; özniteliği olmayan nesnelerde siyaha düşmesin."""
    me = ob.data
    if "skin_tint" not in me.color_attributes:
        a = me.color_attributes.new("skin_tint", "FLOAT_COLOR", "POINT")
        for d in a.data:
            d.color = (*color, 1)


def build_eyes(head, p: FaceParams, parent):
    """Göz küresi + kornea + göz kapağı kabukları. Dönüş: (gözler, kapaklar)."""
    eyes, lids = [], []
    me = head.data
    for side in (1, -1):
        ex, ez = side * p.eye_x, p.eye_z
        # yüzeyin bu noktadaki derinliği
        best = min((v for v in me.vertices if v.co.y < 0), key=lambda v: (v.co.x - ex) ** 2 + (v.co.z - ez) ** 2)
        r = 0.0121
        c = Vector((ex, best.co.y + r * 0.72, ez))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1.0, location=c)
        e = bpy.context.object
        e.scale = (r, r, r)
        e.name = f"eye_{'L' if side > 0 else 'R'}"
        bpy.ops.object.shade_smooth()
        e.data.materials.append(M.eye(iris=p.iris))
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1.04, location=c)
        co = bpy.context.object
        co.name = f"cornea_{'L' if side > 0 else 'R'}"
        bpy.ops.object.shade_smooth()
        co.data.materials.append(M.cornea())
        co.parent = e
        co.location = (0, 0, 0)
        # üst göz kapağı: yarım küre kabuğu, dönerek kapanır
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=32, radius=r * 1.09)
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.0005], context="VERTS")
        lm = bpy.data.meshes.new("lid")
        bm.to_mesh(lm)
        bm.free()
        for poly in lm.polygons:
            poly.use_smooth = True
        lid = bpy.data.objects.new(f"lid_{'L' if side > 0 else 'R'}", lm)
        bpy.context.collection.objects.link(lid)
        lid.location = c
        lid.data.materials.append(head.data.materials[0])
        ensure_tint(lid)
        sol = lid.modifiers.new("solid", "SOLIDIFY")
        sol.thickness = 0.0012
        lid["open_angle"] = -62.0  # derece: X ekseni etrafında geriye
        lid.rotation_euler = (math.radians(-62), 0, 0)
        for o in (e, lid):
            o.parent = parent  # yerel baş uzayında kuruldu: ters matris gerekmez
        eyes.append(e)
        lids.append(lid)
    return eyes, lids


def build_mouth_interior(head, p: FaceParams, parent):
    """Ağız içi (koyu boşluk) + üst/alt diş sırası."""
    objs = {}
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(0, -p.ry * 0.62, p.mouth_z - 0.006))
    cav = bpy.context.object
    cav.scale = (0.03, 0.025, 0.02)
    cav.name = "mouth_cavity"
    cav.data.materials.append(M.emissive("Cavity", (0.02, 0.004, 0.004), 0.0) if False else _dark("Cavity", (0.08, 0.015, 0.015)))
    objs["cavity"] = cav
    for nm, dz in (("teeth_upper", 0.0028), ("teeth_lower", -0.0035)):
        bpy.ops.mesh.primitive_torus_add(major_radius=0.022, minor_radius=0.0032, major_segments=48, minor_segments=8, location=(0, -p.ry * 0.62 + 0.014, p.mouth_z + dz))
        t = bpy.context.object
        t.name = nm
        t.scale = (1.0, 0.85, 0.75)
        bpy.ops.object.shade_smooth()
        t.data.materials.append(_dark("Teeth", (0.78, 0.72, 0.6), rough=0.3, sss=0.3))
        objs[nm] = t
    for o in objs.values():
        o.parent = parent
    return objs


def _dark(name, color, rough=0.6, sss=0.0):
    m = M.NB(name)
    m.bsdf(**{"Base Color": (*color, 1), "Roughness": rough, "Subsurface Weight": sss, "Subsurface Scale": 0.002})
    return m.mat


def build_ears(p: FaceParams, parent, skin_mat):
    ears = []
    for side in (1, -1):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=24, radius=1, location=(side * p.rx * 0.98, 0.006, 0.0))
        e = bpy.context.object
        e.scale = (0.008, 0.019, 0.03)
        e.rotation_euler = (0, side * math.radians(-12), side * math.radians(18))
        bpy.ops.object.shade_smooth()
        e.data.materials.append(skin_mat)
        ensure_tint(e, (0.98, 0.9, 0.88))
        e.name = f"ear_{'L' if side > 0 else 'R'}"
        e.parent = parent
        ears.append(e)
    return ears


def add_hair(head, group, name, count, length, children=10, melanin=0.95, align=(0, 0, -0.5), normal=0.5, clump=0.3, rough=0.0015, radius=0.00009, length_group=None, kink=0.0):
    """Parçacık tabanlı saç/sakal (Cycles'ta kalın eğri olarak render edilir)."""
    mod = head.modifiers.new(name, "PARTICLE_SYSTEM")
    psys = head.particle_systems[-1]
    st = psys.settings
    st.name = name
    st.type = "HAIR"
    st.count = count
    st.hair_length = length
    st.use_advanced_hair = True
    st.normal_factor = normal
    st.object_align_factor = align
    st.factor_random = 0.08
    st.child_type = "INTERPOLATED"
    _set(st, ("child_percent", "child_nbr"), 2)
    st.rendered_child_count = children
    st.child_length = 1.0
    st.clump_factor = clump
    st.roughness_1 = rough
    st.roughness_1_size = 0.6
    st.roughness_endpoint = rough * 0.6
    st.child_radius = 0.004
    st.radius_scale = radius
    st.root_radius = 1.0
    st.tip_radius = 0.15
    st.display_step = 3
    st.render_step = 4
    psys.vertex_group_density = group
    psys.vertex_group_length = length_group or group
    if kink > 0:  # tutam dalgalanması
        st.kink = "WAVE"
        st.kink_amplitude = kink
        st.kink_frequency = 3.0
        st.kink_shape = 0.2
    _calibrate_length(head, psys, length)
    mat = M.hair(f"{name}_mat", melanin=melanin)
    head.data.materials.append(mat)
    st.material = len(head.data.materials)
    # parçacık sistemi alt-yüzeyden (subsurf) önce çalışsın
    while head.modifiers.find(name) > head.modifiers.find("Subsurf"):
        bpy.ops.object.modifier_move_up({"object": head}, modifier=name) if False else _move_up(head, name)
    return psys


def _calibrate_length(ob, psys, target, iters=2):
    """Gelişmiş saçta uzunluk hız vektörüyle belirlenir: ölç, yön çarpanlarını hedefe ölçekle."""
    st = psys.settings
    for _ in range(iters):
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(dg).particle_systems[psys.name]
        lens = [(p.hair_keys[-1].co - p.hair_keys[0].co).length for p in list(ev.particles)[:300] if len(p.hair_keys) > 1]
        lens = [x for x in lens if x > 0]
        if not lens:
            return
        mean = sorted(lens)[len(lens) // 2]
        k = target / mean
        if abs(k - 1) < 0.03:
            return
        st.normal_factor *= k
        st.object_align_factor = tuple(a * k for a in st.object_align_factor)
        st.factor_random *= k
        st.roughness_1 = st.roughness_1


def _set(obj, names, value):
    """Sürümler arası yeniden adlandırılan özellikler için güvenli atama."""
    for n in names:
        if hasattr(obj, n):
            setattr(obj, n, value)
            return True
    return False


def _move_up(ob, name):
    with bpy.context.temp_override(object=ob, active_object=ob):
        bpy.ops.object.modifier_move_up(modifier=name)


# --------------------------- iskelet ---------------------------
@dataclass
class Skeleton:
    arm: bpy.types.Object
    bones: dict = field(default_factory=dict)


def build_upper_rig(name: str, origin: Vector, head_center_z: float):
    """Gövde iskeleti: kök → bel → göğüs → boyun → baş (+ çene)."""
    arm_data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, arm_data)
    bpy.context.collection.objects.link(arm)
    arm.location = origin
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones
    hz = head_center_z

    def bone(n, h, t, parent=None):
        b = eb.new(n)
        b.head, b.tail = Vector(h), Vector(t)
        if parent:
            b.parent = eb[parent]
            b.use_connect = (b.head - eb[parent].tail).length < 1e-4
        return b

    bone("root", (0, 0, hz - 0.95), (0, 0, hz - 0.75))
    bone("spine", (0, 0, hz - 0.75), (0, 0, hz - 0.45), "root")
    bone("chest", (0, 0, hz - 0.45), (0, 0, hz - 0.2), "spine")
    bone("neck", (0, 0.01, hz - 0.2), (0, 0.005, hz - 0.07), "chest")
    bone("head", (0, 0.005, hz - 0.07), (0, 0.0, hz + 0.13), "neck")
    bpy.ops.object.mode_set(mode="OBJECT")
    return Skeleton(arm, {b.name: b for b in arm.pose.bones})


def parent_to_bone(ob, arm, bone):
    bpy.context.view_layer.update()  # yeni atanan konum matrix_world'e yansısın
    mw = ob.matrix_world.copy()
    ob.parent = arm
    ob.parent_type = "BONE"
    ob.parent_bone = bone
    ob.matrix_world = mw


# --------------------------- dudak senkronu ---------------------------
VOWELS = "aeıioöuü"
VISEME = {
    "a": {"jaw_open": 0.75, "lips_wide": 0.15},
    "e": {"jaw_open": 0.45, "lips_wide": 0.55},
    "ı": {"jaw_open": 0.3, "lips_wide": 0.4},
    "i": {"jaw_open": 0.28, "lips_wide": 0.7},
    "o": {"jaw_open": 0.5, "lips_round": 0.75},
    "ö": {"jaw_open": 0.4, "lips_round": 0.7},
    "u": {"jaw_open": 0.28, "lips_round": 0.95},
    "ü": {"jaw_open": 0.25, "lips_round": 0.9},
    "m": {"lips_press": 1.0},
    "b": {"lips_press": 1.0},
    "p": {"lips_press": 1.0},
    "f": {"jaw_open": 0.1, "lips_press": 0.5},
    "v": {"jaw_open": 0.1, "lips_press": 0.45},
    "_": {"jaw_open": 0.18},
}
SHAPES = ("jaw_open", "lips_round", "lips_wide", "lips_press")


def viseme_track(text: str, start: float, duration: float):
    """Türkçe metinden (zaman, şekil ağırlıkları) listesi üretir; süreye ölçeklenir."""
    seq = []
    for ch in text.lower():
        if ch in VOWELS:
            seq.append((ch, 1.35))
        elif ch.isalpha():
            seq.append((ch if ch in VISEME else "_", 0.75))
        elif ch == " ":
            seq.append((None, 0.35))
        elif ch in ",.;!?":
            seq.append((None, 1.6))
    total = sum(d for _, d in seq)
    t = start
    out = []
    for ch, d in seq:
        dt = d / total * duration
        w = {k: 0.0 for k in SHAPES}
        if ch:
            w.update(VISEME[ch])
        out.append((t + dt * 0.5, w))
        t += dt
    out.append((start + duration + 0.12, {k: 0.0 for k in SHAPES}))
    return out


def key_lipsync(head, teeth_lower, track, fps):
    keys = head.data.shape_keys.key_blocks
    for k in SHAPES:
        keys[k].value = 0
        keys[k].keyframe_insert("value", frame=1)
    prev = {k: 0.0 for k in SHAPES}
    for t, w in track:
        f = 1 + t * fps
        for k in SHAPES:
            # yumuşatma: önceki pozla harmanla (koartikülasyon)
            v = 0.7 * w[k] + 0.3 * prev[k]
            keys[k].value = v
            keys[k].keyframe_insert("value", frame=f)
        if teeth_lower is not None:
            teeth_lower.rotation_euler.x = math.radians(14) * 0.6 * w["jaw_open"]
            teeth_lower.keyframe_insert("rotation_euler", index=0, frame=f)
        prev = w


def key_blinks(lids, frames, fps):
    for lid in lids:
        oa = math.radians(lid["open_angle"])
        lid.rotation_euler.x = oa
        lid.keyframe_insert("rotation_euler", index=0, frame=1)
        for f in frames:
            for df, ang in ((0, oa), (2, math.radians(-4)), (3, math.radians(-4)), (6, oa)):
                lid.rotation_euler.x = ang
                lid.keyframe_insert("rotation_euler", index=0, frame=f + df)
