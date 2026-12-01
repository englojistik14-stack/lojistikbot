"""Dönem kıyafetleri: Osmanlı sarığı (kavuk), kaftan, entari yakası."""
from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector

from . import materials as M


def _mesh_from_bm(name, bm, smooth=True):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    return ob


def turban(center=(0, 0.012, 0.072), size=(0.118, 0.13, 0.085), folds=15, cap_color=(0.16, 0.012, 0.02)):
    """Spiral sargı kıvrımlı büyük beyaz sarık + tepede bordo kavuk."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=128, v_segments=72, radius=1.0)
    rx, ry, rz = size
    for v in bm.verts:
        d = v.co.normalized()
        th = math.atan2(d.y, d.x)
        h = d.z
        # alt kısmı alına oturacak şekilde düzleştir
        z = d.z * rz
        if h < -0.25:
            z = -0.25 * rz + (h + 0.25) * rz * 0.35
        # çapraz sargı katları: faz sapması + kıvrım genliği düzensiz
        ph = folds * (h * 0.5 + 0.5) * math.pi + th * 1.0 + 0.9 * math.sin(th * 3 + h * 5) + 0.5 * math.sin(th * 11 - h * 7)
        band = math.sin(ph)
        band = math.copysign(abs(band) ** 0.6, band)
        amp = 0.018 * (0.6 + 0.4 * math.sin(th * 2.3 + h * 4.1))
        bulge = 1 + amp * band + 0.006 * math.sin(th * 17 + h * 23)
        v.co = Vector((d.x * rx * bulge, d.y * ry * bulge, z))
    ob = _mesh_from_bm("turban", bm)
    ob.location = center
    sub = ob.modifiers.new("Subsurf", "SUBSURF")
    sub.levels, sub.render_levels = 1, 2
    mat = M.fabric("Muslin", color=(0.82, 0.78, 0.7), sheen=0.5, roughness=0.8, weave=900)
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.15
    b.inputs["Subsurface Scale"].default_value = 0.01
    ob.data.materials.append(mat)
    # kavuk (tepe)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.036, depth=0.05, location=(center[0], center[1], center[2] + rz * 0.92))
    cap = bpy.context.object
    cap.name = "kavuk"
    bev = cap.modifiers.new("bevel", "BEVEL")
    bev.width, bev.segments = 0.012, 4
    bpy.ops.object.shade_smooth()
    cap.data.materials.append(M.fabric("KavukVelvet", color=cap_color, sheen=0.35, roughness=0.7))
    return ob, cap


def kaftan(chest_z=-0.33, color=(0.05, 0.005, 0.01), inner=(0.32, 0.23, 0.11)):
    """Gövde + omuzlar + kollar (eller arkada). Kadife brokar kaftan, altın işlemeli entari yakası."""
    bm = bmesh.new()
    rings, segs = 40, 96
    verts = []
    for i in range(rings + 1):
        t = i / rings  # 0 = boyun dibi, 1 = bel altı
        z = -0.17 - t * 0.75
        # omuz profili: boyundan hızla genişler
        w = 0.07 + 0.17 * min(1, (t / 0.13) ** 0.6) - 0.02 * max(0, t - 0.5)
        dpt = 0.055 + 0.06 * min(1, (t / 0.15) ** 0.7)
        drop = 0.06 * min(1, t / 0.13)
        row = []
        for j in range(segs):
            a = j / segs * 2 * math.pi
            cx, cy = math.cos(a), math.sin(a)
            shoulder = abs(cx) ** 3 * drop
            fold = 0.004 * math.sin(a * 23 + t * 6) * t
            row.append(bm.verts.new(((w + fold) * cx, (dpt + fold) * cy + 0.01, z - shoulder + 0.02)))
        verts.append(row)
    for i in range(rings):
        for j in range(segs):
            bm.faces.new((verts[i][j], verts[i][(j + 1) % segs], verts[i + 1][(j + 1) % segs], verts[i + 1][j]))
    body = _mesh_from_bm("kaftan", bm)
    sub = body.modifiers.new("Subsurf", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1
    body.data.materials.append(M.fabric("KaftanVelvet", color=color, sheen=0.85, roughness=0.65, weave=420, pattern="brocade", pattern_scale=46.0, pattern_strength=0.1))
    # kollar: omuzdan aşağı-geriye (eller sırtta kavuşur)
    for side in (1, -1):
        pts = [Vector((side * 0.215, 0.02, -0.25)), Vector((side * 0.24, 0.06, -0.5)), Vector((side * 0.16, 0.16, -0.7))]
        cu = bpy.data.curves.new("sleeve", "CURVE")
        cu.dimensions = "3D"
        sp = cu.splines.new("BEZIER")
        sp.bezier_points.add(len(pts) - 1)
        for bp, p in zip(sp.bezier_points, pts):
            bp.co = p
            bp.handle_left_type = bp.handle_right_type = "AUTO"
        cu.bevel_depth = 0.055
        cu.bevel_resolution = 6
        cu.resolution_u = 16
        sl = bpy.data.objects.new(f"sleeve_{side}", cu)
        bpy.context.collection.objects.link(sl)
        sl.data.materials.append(body.data.materials[0])
        sl.parent = body
    # yaka: altın işlemeli entari + öndeki açıklık
    bpy.ops.mesh.primitive_torus_add(major_radius=0.075, minor_radius=0.016, major_segments=64, minor_segments=16, location=(0, 0.0, -0.165))
    collar = bpy.context.object
    collar.name = "collar"
    collar.scale = (1.0, 0.85, 0.7)
    bpy.ops.object.shade_smooth()
    collar.data.materials.append(M.fabric("EntariGold", color=inner, sheen=0.4, roughness=0.45, weave=600, pattern="brocade"))
    collar.parent = body
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.075, -0.5))
    trim = bpy.context.object
    trim.name = "front_trim"
    trim.scale = (0.03, 0.02, 0.62)
    bev = trim.modifiers.new("b", "BEVEL")
    bev.width, bev.segments = 0.008, 3
    trim.data.materials.append(M.metal("GoldTrim", color=(0.8, 0.58, 0.25), roughness=0.35))
    trim.parent = body
    return body


def neck(skin_mat, top=-0.03, bottom=-0.2):
    from .human import ensure_tint

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.052, depth=top - bottom, location=(0, 0.018, (top + bottom) / 2))
    n = bpy.context.object
    n.name = "neck"
    n.scale = (1.0, 0.95, 1.0)
    bpy.ops.object.shade_smooth()
    n.data.materials.append(skin_mat)
    ensure_tint(n, (0.95, 0.92, 0.9))
    sub = n.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = sub.render_levels = 1
    return n


def wound_turban(center=(0, 0.008, 0.07), dome=(0.104, 0.116, 0.082), bands=9, seed=7, cap_color=(0.16, 0.012, 0.02)):
    """Sarılmış sarık v2: kubbeye eğik açılarla sarılan, üst üste binen kumaş şeritleri.

    Her şerit: kubbe yüzeyinde eğimli bir yörünge, kesitte kabarık (puf) profil, ince plili kırışıklar.
    Şeritler katman katman dışa itilir; uçlar sarığın içine kıvrılır.
    """
    import random

    rnd = random.Random(seed)
    rx, ry, rz = dome
    objs = []
    mat = M.fabric("MuslinV2", color=(0.8, 0.76, 0.68), sheen=0.55, roughness=0.85, weave=1400)
    _wrinkle_bump(mat)
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Subsurface Weight"].default_value = 0.2
    b.inputs["Subsurface Scale"].default_value = 0.008
    nu, nv = 220, 18
    for k in range(bands):
        h0 = -0.55 + k * (1.25 / bands)  # kubbe yüksekliği (-1 alt, +1 tepe)
        tilt = rnd.uniform(0.18, 0.32) * (1 if k % 2 == 0 else -1)
        phase = rnd.uniform(0, math.tau)
        width = rnd.uniform(0.30, 0.38)
        layer = 1.0 + 0.018 * k + rnd.uniform(0, 0.012)
        bm = bmesh.new()
        grid = []
        for i in range(nu + 1):
            th = i / nu * math.tau
            row = []
            for j in range(nv + 1):
                v = j / nv - 0.5
                h = h0 + tilt * math.sin(th + phase) + v * width
                h = max(-0.8, min(0.97, h))
                ca = math.sqrt(max(0.0, 1 - h * h))
                # kesit kabarıklığı + plili kırışıklar + şeridin boyunca hafif dalga
                puff = 0.022 * math.cos(math.pi * v) ** 0.8 + 0.0025 * math.sin(v * math.pi * 5 + th * 3) * math.cos(math.pi * v)
                wav = 0.004 * math.sin(th * 9 + phase) + 0.002 * math.sin(th * 23 + k)
                r = layer + puff + wav
                x, y = math.cos(th) * ca * rx * r, math.sin(th) * ca * ry * r
                z = h * rz * (1.0 + 0.6 * puff) if h > -0.3 else (-0.3 + (h + 0.3) * 0.35) * rz
                row.append(bm.verts.new((x, y, z)))
            grid.append(row)
        for i in range(nu):
            for j in range(nv):
                bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        ob = _mesh_from_bm(f"turban_band_{k}", bm)
        sol = ob.modifiers.new("solid", "SOLIDIFY")
        sol.thickness = 0.0025
        sub = ob.modifiers.new("sub", "SUBSURF")
        sub.levels, sub.render_levels = 1, 1
        ob.data.materials.append(mat)
        ob.location = center
        objs.append(ob)
    # iç kubbe (boşlukları kapatan alt katman)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1, location=center)
    core_ = bpy.context.object
    core_.scale = (rx * 0.99, ry * 0.99, rz * 0.97)
    bpy.ops.object.shade_smooth()
    core_.data.materials.append(mat)
    objs.append(core_)
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.034, depth=0.04, location=(center[0], center[1], center[2] + rz * 1.02))
    cap = bpy.context.object
    cap.name = "kavuk"
    bev = cap.modifiers.new("bevel", "BEVEL")
    bev.width, bev.segments = 0.012, 5
    bpy.ops.object.shade_smooth()
    cap.data.materials.append(M.fabric("KavukVelvet", color=cap_color, sheen=0.35, roughness=0.7, weave=500))
    objs.append(cap)
    return objs


def sstep_local(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def neck_v2(skin_mat, top=0.012, bottom=-0.26, tilt_deg=12):
    """Elips kesitli, öne eğik boyun: çene altından kafatası tabanına bağlanır."""
    from .human import ensure_tint

    bm = bmesh.new()
    rings, segs = 24, 64
    rows = []
    for i in range(rings + 1):
        t = i / rings
        z = top + (bottom - top) * t
        top_taper = sstep_local(0.0, 0.18, t)
        rx = (0.03 + 0.024 * top_taper) + 0.012 * t ** 2
        ry = (0.034 + 0.024 * top_taper) + 0.006 * t
        cy = 0.018 - math.tan(math.radians(tilt_deg)) * (z - top) * -1 * 0.0 + 0.012 * (1 - t)
        row = []
        for j in range(segs):
            a = j / segs * math.tau
            adam = 0.004 * math.exp(-((a - 1.5 * math.pi) ** 2) / 0.05) * math.exp(-((t - 0.45) ** 2) / 0.02)
            row.append(bm.verts.new((rx * math.cos(a), cy + (ry + adam) * math.sin(a) - math.sin(math.radians(tilt_deg)) * (top - z), z)))
        rows.append(row)
    for i in range(rings):
        for j in range(segs):
            bm.faces.new((rows[i][j], rows[i][(j + 1) % segs], rows[i + 1][(j + 1) % segs], rows[i + 1][j]))
    n = _mesh_from_bm("neck", bm)
    n.data.materials.append(skin_mat)
    ensure_tint(n, (0.93, 0.9, 0.88))
    sub = n.modifiers.new("Subsurf", "SUBSURF")
    sub.levels = sub.render_levels = 1
    return n


def _wrinkle_bump(mat, scale=24.0, strength=0.1):
    """Kumaşa ince, yönlü kırışıklar: dalga + gürültü kabartısını mevcut dokuma kabartısıyla zincirler."""
    nt = mat.node_tree
    b = nt.nodes["Principled BSDF"]
    old = b.inputs["Normal"].links[0].from_node if b.inputs["Normal"].links else None
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wv = nt.nodes.new("ShaderNodeTexWave")
    wv.wave_type = "BANDS"
    wv.inputs["Scale"].default_value = scale
    wv.inputs["Distortion"].default_value = 14.0
    wv.bands_direction = "DIAGONAL"
    wv.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], wv.inputs["Vector"])
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = 0.002
    nt.links.new(wv.outputs["Fac"], bp.inputs["Height"])
    if old is not None:
        nt.links.new(old.outputs["Normal"], bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
