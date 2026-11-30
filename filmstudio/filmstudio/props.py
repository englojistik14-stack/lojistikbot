"""Çevre ve aksesuarlar: otağ (çadır), masa, mumlar ve titreyen ışıkları, prosedürel eski harita, kilim."""
from __future__ import annotations

import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Vector

from . import materials as M


def tent(radius=3.4, wall=2.5, peak=4.2, color=(0.2, 0.02, 0.025)):
    """İçeriden görülen kubbeli imparatorluk otağı: dikey kumaş kıvrımları, altın kenar şeritleri."""
    bm = bmesh.new()
    segs, rings = 128, 40
    rows = []
    for i in range(rings + 1):
        t = i / rings
        if t < 0.6:
            z, r = t / 0.6 * wall, radius
        else:
            u = (t - 0.6) / 0.4
            z, r = wall + u * (peak - wall), radius * (1 - u) ** 0.85 + 0.12
        row = []
        for j in range(segs):
            a = j / segs * 2 * math.pi
            fold = 0.06 * math.sin(a * 48) * (1 - abs(t - 0.3)) + 0.02 * math.sin(a * 13 + t * 9)
            sag = -0.08 * math.sin(math.pi * min(1, max(0, (t - 0.6) / 0.4))) * (0.5 + 0.5 * math.cos(a * 16))
            row.append(bm.verts.new(((r + fold) * math.cos(a), (r + fold) * math.sin(a), z + sag)))
        rows.append(row)
    for i in range(rings):
        for j in range(segs):
            bm.faces.new((rows[i][j], rows[i + 1][j], rows[i + 1][(j + 1) % segs], rows[i][(j + 1) % segs]))
    me = bpy.data.meshes.new("tent")
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new("tent", me)
    bpy.context.collection.objects.link(ob)
    ob.data.materials.append(M.fabric("TentSilk", color=color, sheen=0.7, roughness=0.6, weave=160, pattern="brocade", pattern_scale=9.0, pattern_strength=0.16))
    # orta direk
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.06, depth=peak, location=(0.0, radius * 0.55, peak / 2))
    pole = bpy.context.object
    pole.data.materials.append(M.wood("PoleWood", (0.12, 0.06, 0.03)))
    # altın şerit
    bpy.ops.mesh.primitive_torus_add(major_radius=radius - 0.05, minor_radius=0.025, major_segments=128, minor_segments=8, location=(0, 0, wall))
    bpy.context.object.data.materials.append(M.metal("TentGold", (0.7, 0.5, 0.2), 0.4, 0.5))
    return ob


def kilim_floor(size=8.0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(0, 0, 0))
    fl = bpy.context.object
    m = M.NB("Kilim")
    b = m.bsdf(Roughness=0.9, **{"Sheen Weight": 0.4})
    tc = m.n("ShaderNodeTexCoord", (-1000, 0))
    br = m.n("ShaderNodeTexBrick", (-750, 0), Scale=6.0, offset=0.5)
    br.inputs["Color1"].default_value = (0.32, 0.05, 0.04, 1)
    br.inputs["Color2"].default_value = (0.18, 0.08, 0.04, 1)
    br.inputs["Mortar"].default_value = (0.5, 0.38, 0.16, 1)
    br.inputs["Mortar Size"].default_value = 0.03
    m.link(tc, "Object", br, "Vector")
    m.link(br, "Color", b, "Base Color")
    bump = m.bump(br, "Fac", strength=0.2, distance=0.003)
    m.link(bump, "Normal", b, "Normal")
    fl.data.materials.append(m.mat)
    return fl


def table(center=(0, -0.15, 0.0), size=(1.5, 0.85), height=0.95):
    cx, cy, _ = center
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, cy, height - 0.03))
    top = bpy.context.object
    top.name = "table_top"
    top.scale = (size[0], size[1], 0.06)
    bev = top.modifiers.new("bevel", "BEVEL")
    bev.width, bev.segments = 0.012, 3
    wood = M.wood("TableWood", (0.14, 0.065, 0.03))
    top.data.materials.append(wood)
    for sx in (-1, 1):
        for sy in (-1, 1):
            bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.035, depth=height - 0.06, location=(cx + sx * (size[0] / 2 - 0.08), cy + sy * (size[1] / 2 - 0.08), (height - 0.06) / 2))
            bpy.context.object.data.materials.append(wood)
    return top


def parchment_map_image(w=1600, h=1100, seed=1462):
    """Tuna havzasını andıran prosedürel eski harita (mürekkep nehirler, dağ işaretleri, ordugâh simgeleri)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    base = np.stack([np.full((h, w), c, np.float32) for c in (0.76, 0.63, 0.42)], -1)

    def blobs(n, scale, amp):
        acc = np.zeros((h, w), np.float32)
        for _ in range(n):
            cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(scale * 0.4, scale)
            acc += amp * np.exp(-(((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)))
        return acc

    stain = blobs(60, 160, 0.08) + blobs(200, 30, 0.04)
    edge = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / 120.0
    darken = np.clip(1 - edge, 0, 1) ** 2 * 0.45 + stain
    img = base * (1 - darken[..., None])
    ink = np.zeros((h, w), np.float32)

    def stroke(points, width):
        nonlocal ink
        for (x0, y0), (x1, y1) in zip(points[:-1], points[1:]):
            n = int(max(abs(x1 - x0), abs(y1 - y0)))
            for k in range(n):
                px, py = x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n
                x_, y_ = int(px), int(py)
                r = int(width) + 1
                ys, xs = slice(max(0, y_ - r), min(h, y_ + r)), slice(max(0, x_ - r), min(w, x_ + r))
                d = np.sqrt((xx[ys, xs] - px) ** 2 + (yy[ys, xs] - py) ** 2)
                ink[ys, xs] = np.maximum(ink[ys, xs], np.clip(width - d + 1, 0, 1))

    # Tuna: batıdan doğuya kıvrılan ana nehir
    xs = np.linspace(80, w - 80, 60)
    danube = [(x, 520 + 120 * math.sin(x / 260) + 40 * math.sin(x / 70)) for x in xs]
    stroke(danube, 7)
    for k in range(6):  # kollar
        x0 = rng.uniform(200, w - 200)
        y0 = 520 + 120 * math.sin(x0 / 260)
        pts = [(x0, y0)]
        for _ in range(12):
            pts.append((pts[-1][0] + rng.uniform(-30, 30), pts[-1][1] + (1 if k % 2 else -1) * rng.uniform(15, 35)))
        stroke(pts, 3)
    for _ in range(40):  # dağ işaretleri
        cx, cy = rng.uniform(100, w - 100), rng.uniform(80, 360)
        stroke([(cx - 18, cy + 14), (cx, cy - 14), (cx + 18, cy + 14)], 2)
    for _ in range(14):  # ordugâh çadırları (güneyde)
        cx, cy = rng.uniform(300, w - 300), rng.uniform(760, 980)
        stroke([(cx - 12, cy + 10), (cx, cy - 12), (cx + 12, cy + 10), (cx - 12, cy + 10)], 2)
    # pusula gülü
    cx, cy = w - 210, h - 210
    for a in range(0, 360, 45):
        L = 110 if a % 90 == 0 else 60
        stroke([(cx, cy), (cx + L * math.cos(math.radians(a)), cy + L * math.sin(math.radians(a)))], 2)
    # sefer rotası (kesik kırmızı çizgi)
    route = [(420, 900), (520, 820), (640, 760), (760, 700), (860, 640)]
    red = np.zeros((h, w), np.float32)
    save = ink
    ink = red
    for i in range(len(route) - 1):
        a, b = route[i], route[i + 1]
        stroke([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)], 4)
    red, ink = ink, save
    ink_col = np.array([0.12, 0.08, 0.05], np.float32)
    img = img * (1 - ink[..., None] * 0.85) + ink_col * ink[..., None] * 0.85
    img = img * (1 - red[..., None] * 0.8) + np.array([0.45, 0.05, 0.04], np.float32) * red[..., None] * 0.8
    img *= 1 + rng.normal(0, 0.025, (h, w, 1)).astype(np.float32)
    im = bpy.data.images.new("old_map", w, h, alpha=False)
    rgba = np.concatenate([np.clip(img, 0, 1), np.ones((h, w, 1), np.float32)], -1)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.pack()
    return im


def map_on_table(z=0.952, center=(-0.05, -0.12), size=(0.9, 0.62)):
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=40, size=1, location=(center[0], center[1], z))
    mp = bpy.context.object
    mp.name = "map"
    mp.scale = (size[0], size[1], 1)
    for v in mp.data.vertices:  # köşelerde kıvrılan parşömen
        x, y = v.co.x, v.co.y
        v.co.z = 0.018 * (abs(x) * 2) ** 6 + 0.012 * (abs(y) * 2) ** 8 + 0.001 * math.sin(x * 40) * math.sin(y * 31)
    bpy.ops.object.shade_smooth()
    mp.rotation_euler.z = math.radians(-6)
    mp.data.materials.append(M.image_material("MapParchment", parchment_map_image(), roughness=0.7, bump_strength=0.06))
    return mp


def candle(loc, height=0.16, radius=0.022, holder=True, seed=0, power=6.0):
    """Mum + pirinç şamdan + emissive alev + titreyen nokta ışık (gürültü F-curve)."""
    rnd = random.Random(seed)
    x, y, z = loc
    objs = []
    if holder:
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius * 2.6, depth=0.012, location=(x, y, z + 0.006))
        dish = bpy.context.object
        bev = dish.modifiers.new("b", "BEVEL")
        bev.width, bev.segments = 0.004, 3
        bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius * 0.9, depth=0.05, location=(x, y, z + 0.035))
        stem = bpy.context.object
        brass = M.metal(f"Brass{seed}", (0.78, 0.56, 0.28), roughness=0.28, tarnish=0.45)
        for o in (dish, stem):
            o.data.materials.append(brass)
            objs.append(o)
        z += 0.06
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=radius, depth=height, location=(x, y, z + height / 2))
    c = bpy.context.object
    c.name = f"candle_{seed}"
    for v in c.data.vertices:  # eriyen üst kenar
        if v.co.z > 0:
            v.co.z -= rnd.uniform(0, 0.012) * (1 + math.sin(math.atan2(v.co.y, v.co.x) * 3))
    bev = c.modifiers.new("b", "BEVEL")
    bev.width, bev.segments = 0.003, 3
    c.data.materials.append(M.wax())
    top = z + height
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.0012, depth=0.012, location=(x, y, top + 0.004))
    bpy.context.object.data.materials.append(M.emissive("Wick", (0.02, 0.01, 0.005), 0.0))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.007, location=(x, y, top + 0.018))
    fl = bpy.context.object
    fl.name = f"flame_{seed}"
    fl.scale = (1.0, 1.0, 2.6)
    fl.data.materials.append(M.flame(strength=55))
    fl.visible_shadow = False
    bpy.ops.object.light_add(type="POINT", location=(x, y, top + 0.03))
    L = bpy.context.object
    L.data.energy = power
    L.data.shadow_soft_size = 0.012
    L.data.color = (1.0, 0.56, 0.22)
    # titreşim: enerji + alev ölçeği gürültüyle
    L.data.keyframe_insert("energy", frame=1)
    fc = L.data.animation_data.action.fcurves[0] if hasattr(L.data.animation_data.action, "fcurves") else None
    _noise_fcurve(L.data, "energy", strength=power * 0.35, scale=3 + rnd.random() * 2, phase=rnd.random() * 100)
    fl.keyframe_insert("scale", frame=1)
    _noise_fcurve(fl, "scale", strength=0.25, scale=2.5, phase=rnd.random() * 100, index=2)
    fl.keyframe_insert("location", frame=1)
    _noise_fcurve(fl, "location", strength=0.0012, scale=2.0, phase=rnd.random() * 100, index=0)
    objs += [c, fl, L]
    return objs


def _fcurves(idblock):
    act = idblock.animation_data.action
    if hasattr(act, "fcurves"):
        return act.fcurves
    # Blender 5: katmanlı aksiyonlar
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                return bag.fcurves
    return []


def _noise_fcurve(idblock, path, strength, scale, phase, index=None):
    for fc in _fcurves(idblock):
        if fc.data_path == path and (index is None or fc.array_index == index):
            mod = fc.modifiers.new("NOISE")
            mod.strength = strength
            mod.scale = scale
            mod.phase = phase
            mod.depth = 1


def haze_volume(center=(0, 0, 1.3), size=(5, 5, 2.6), density=0.012):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center)
    v = bpy.context.object
    v.name = "haze"
    v.scale = size
    v.data.materials.append(M.volume("TentHaze", density=density, color=(1.0, 0.85, 0.7), anisotropy=0.45))
    return v


def lantern(loc, power=8.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.07, depth=0.18, location=loc)
    o = bpy.context.object
    o.data.materials.append(M.emissive("LanternGlow", (1.0, 0.55, 0.2), 6.0))
    bpy.ops.object.light_add(type="POINT", location=loc)
    L = bpy.context.object
    L.data.energy = power
    L.data.color = (1.0, 0.55, 0.22)
    L.data.shadow_soft_size = 0.06
    return o, L
