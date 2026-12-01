"""Prosedürel cilt detay haritaları (hazır doku yok): yükseklik, renk ve pürüzlülük.

Haritalar yüze önden (X-Z düzlemi) yansıtılır; HeadParams'taki anatomik noktalara göre yerleşir.
Çözünürlük: 2048² → piksel başına ≈0,09 mm (gözenek ölçeği).
"""
from __future__ import annotations

import math

import bpy
import numpy as np

from .face import HeadParams, Head

X0, X1 = -0.095, 0.095
Z0, Z1 = -0.135, 0.145


def _blur(img, sigma_px):
    """FFT tabanlı Gauss bulanıklığı (scipy gerektirmez)."""
    h, w = img.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    g = np.exp(-2 * (math.pi * sigma_px) ** 2 * (fx * fx + fy * fy))
    return np.real(np.fft.ifft2(np.fft.fft2(img) * g))


class Canvas:
    def __init__(self, res=2048):
        self.res = res
        self.px = (X1 - X0) / res
        zs = np.linspace(Z1, Z0, res, dtype=np.float32)  # satır 0 = üst
        xs = np.linspace(X0, X1, res, dtype=np.float32)
        self.X, self.Z = np.meshgrid(xs, zs)

    def ij(self, x, z):
        return int((Z1 - z) / (Z1 - Z0) * self.res), int((x - X0) / (X1 - X0) * self.res)

    def groove(self, img, pts, width, depth, taper=True):
        """Polyline boyunca ince oluk (Gauss kesit), uçlara doğru incelir."""
        n = len(pts) - 1
        for k in range(n):
            (ax, az), (bx, bz) = pts[k], pts[k + 1]
            pad = width * 4
            i0, j0 = self.ij(min(ax, bx) - pad, max(az, bz) + pad)
            i1, j1 = self.ij(max(ax, bx) + pad, min(az, bz) - pad)
            i0, j0 = max(0, i0), max(0, j0)
            i1, j1 = min(self.res, i1 + 1), min(self.res, j1 + 1)
            if i1 <= i0 or j1 <= j0:
                continue
            X, Z = self.X[i0:i1, j0:j1], self.Z[i0:i1, j0:j1]
            vx, vz = bx - ax, bz - az
            L2 = vx * vx + vz * vz + 1e-12
            t = np.clip(((X - ax) * vx + (Z - az) * vz) / L2, 0, 1)
            d = np.hypot(X - (ax + t * vx), Z - (az + t * vz))
            s = (k + t) / n
            amp = depth * (np.clip(np.sin(np.pi * np.clip(s, 0, 1)), 0, None) ** 0.6 if taper else 1.0)
            img[i0:i1, j0:j1] = np.minimum(img[i0:i1, j0:j1], -amp * np.exp(-((d / width) ** 2)))


def g2(X, Z, cx, cz, sx, sz):
    return np.exp(-(((X - cx) / sx) ** 2) - (((Z - cz) / sz) ** 2))


def build_maps(p: HeadParams, res=2048, seed=1432):
    rng = np.random.default_rng(seed)
    C = Canvas(res)
    X, Z = C.X, C.Z
    AX = np.abs(X)
    H = Head(p)

    # ---------- gözenek yoğunluğu (burun, yanak, alında fazla)
    dens = 0.35 + 0.9 * g2(AX, Z, 0.0, -0.015, 0.014, 0.022) + 0.6 * g2(AX, Z, 0.038, -0.012, 0.02, 0.02) + 0.4 * g2(AX, Z, 0.0, 0.06, 0.05, 0.03)
    pits = np.zeros((res, res), np.float32)
    n = int(res * res * 0.012)
    ii = rng.integers(0, res, n)
    jj = rng.integers(0, res, n)
    keep = rng.random(n) < (dens[ii, jj] / dens.max())
    np.add.at(pits, (ii[keep], jj[keep]), 1.0)
    pores = -_blur(pits, 0.9) * 6.0
    micro = _blur(rng.normal(0, 1, (res, res)).astype(np.float32), 1.6) * 0.5
    height = pores + micro

    # ---------- kırışıklıklar
    lines = np.zeros((res, res), np.float32)
    for s in (1, -1):
        ox = s * (p.eye_x + p.fissure_w + 0.0025)
        oz = p.eye_z + p.canthal_tilt
        # göz kenarı (kaz ayağı): ışınsal yelpaze
        for a in np.linspace(-45, 30, 6):
            a = math.radians(a + rng.uniform(-5, 5))
            L = rng.uniform(0.008, 0.015)
            pts = [(ox + s * math.cos(a) * L * t + s * 0.0006 * math.sin(t * 7), oz + math.sin(a) * L * t) for t in np.linspace(0, 1, 8)]
            C.groove(lines, pts, 0.00018, 1.0)
        # göz altı ince yaylar
        for k in range(3):
            zc = p.eye_z - p.fissure_dn - 0.0028 - k * 0.0022
            pts = [(s * (p.eye_x + u * p.fissure_w * 0.95), zc - 0.0018 * (1 - u * u)) for u in np.linspace(-0.7, 0.9, 10)]
            C.groove(lines, pts, 0.00016, 0.6 - 0.15 * k)
        # nazolabial çizgi
        pts = [(s * (p.nose_w + 0.003 + t * (p.mouth_w - p.nose_w + 0.004)), -0.027 + t * (p.mouth_z - 0.006 + 0.027)) for t in np.linspace(0, 1, 12)]
        C.groove(lines, pts, 0.0007, 0.42)
        # kaş arası dikey çizgiler
        C.groove(lines, [(s * 0.0042, p.eye_z + 0.012), (s * 0.0048, p.eye_z + 0.03)], 0.0003, 0.9)
    # alın çizgileri (sarık kenarına kadar)
    for k in range(4):
        zc = p.eye_z + 0.034 + k * 0.0075
        pts = [(x, zc + 0.0012 * math.sin(x * 140 + k) - 0.004 * (x / 0.05) ** 2) for x in np.linspace(-0.045, 0.045, 24)]
        C.groove(lines, pts, 0.00025, 0.7)
    # dudak dikey çizgileri
    for x in np.linspace(-p.mouth_w * 0.85, p.mouth_w * 0.85, 46):
        x = float(x) + rng.uniform(-0.0004, 0.0004)
        zu, zl = H.upper_vermilion(x), H.lower_vermilion(x)
        mz = H.mouth_line(x)
        C.groove(lines, [(x, zu - 0.0008), (x + rng.uniform(-0.0003, 0.0003), mz + 0.0006)], 0.00012, 0.5)
        C.groove(lines, [(x, mz - 0.0006), (x + rng.uniform(-0.0003, 0.0003), zl + 0.0009)], 0.00012, 0.55)
    height = height + lines * 1.0
    height = (height - height.mean()) / (np.abs(height).max() + 1e-6) * 0.5 + 0.5

    # ---------- renk (albedo çarpanı)
    alb = np.ones((res, res, 3), np.float32)
    blotch = _blur(rng.normal(0, 1, (res, res)).astype(np.float32), 22) * 6
    alb *= (1 + 0.05 * blotch[..., None] * np.array([0.6, 1.0, 0.9], np.float32))
    cap = _blur(rng.normal(0, 1, (res, res)).astype(np.float32), 4) * 3
    redzone = 0.6 * g2(AX, Z, 0.0, -0.02, 0.012, 0.016) + 0.5 * g2(AX, Z, 0.042, -0.01, 0.016, 0.016)
    alb[..., 1] *= 1 - 0.06 * np.clip(cap, 0, None) * redzone
    alb[..., 2] *= 1 - 0.05 * np.clip(cap, 0, None) * redzone
    for _ in range(5):  # seyrek benler
        cx, cz = rng.uniform(-0.07, 0.07), rng.uniform(-0.04, 0.08)
        r = rng.uniform(0.0003, 0.0008)
        m = g2(X, Z, cx, cz, r, r)[..., None]
        alb *= 1 - 0.28 * m * np.array([0.7, 0.85, 0.9], np.float32)
    # sakal kökleri (kıl dibi noktaları)
    beard_zone = (Z < -0.03).astype(np.float32) * (1 - g2(AX, Z, 0, p.mouth_z, p.mouth_w * 1.1, 0.008))
    dots = np.zeros((res, res), np.float32)
    n = int(res * res * 0.02)
    ii, jj = rng.integers(0, res, n), rng.integers(0, res, n)
    np.add.at(dots, (ii, jj), 1.0)
    dots = np.clip(_blur(dots, 0.7) * 5, 0, 1) * beard_zone
    alb *= (1 - 0.35 * dots)[..., None]
    alb *= (1 + 0.06 * (height - 0.5) * 2)[..., None]  # oyuklarda hafif koyulaşma

    # ---------- pürüzlülük
    rough = 0.55 - 0.12 * (g2(AX, Z, 0.0, 0.05, 0.03, 0.03) + g2(AX, Z, 0.0, -0.01, 0.01, 0.03))
    lipm = np.zeros_like(rough)
    for j, x in enumerate(np.linspace(X0, X1, res)):
        pass
    lip = g2(AX, Z, 0.0, p.mouth_z, p.mouth_w, 0.007)
    rough = rough - 0.18 * lip + 0.08 * (height - 0.5)
    rough = np.clip(rough, 0.25, 0.75)
    return height.astype(np.float32), np.clip(alb, 0, 1.5).astype(np.float32), rough.astype(np.float32)


def _to_image(name, arr, non_color=True):
    res = arr.shape[0]
    if arr.ndim == 2:
        rgba = np.stack([arr, arr, arr, np.ones_like(arr)], -1)
    else:
        rgba = np.concatenate([arr, np.ones(arr.shape[:2] + (1,), np.float32)], -1)
    im = bpy.data.images.new(name, res, res, alpha=False, float_buffer=True)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.pack()
    if non_color:
        im.colorspace_settings.name = "Non-Color"
    return im


def apply_to_skin(mat, p: HeadParams, res=2048, strength=0.55):
    """Detay haritalarını mevcut cilt malzemesine bağlar (önden yansıtma + yan maske)."""
    height, alb, rough = build_maps(p, res)
    ih = _to_image("skin_height", height)
    ia = _to_image("skin_albedo_mul", alb)
    ir = _to_image("skin_rough", rough)
    nt = mat.node_tree
    N = nt.nodes
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])

    def remap(src, a, c):
        m = N.new("ShaderNodeMapRange")
        m.inputs["From Min"].default_value = a
        m.inputs["From Max"].default_value = c
        nt.links.new(src, m.inputs["Value"])
        return m.outputs["Result"]

    u = remap(sep.outputs["X"], X0, X1)
    v = remap(sep.outputs["Z"], Z0, Z1)
    uv = N.new("ShaderNodeCombineXYZ")
    nt.links.new(u, uv.inputs["X"])
    nt.links.new(v, uv.inputs["Y"])
    # yan maske: yalnızca ön yüzde (y<0) tam etki
    mask = N.new("ShaderNodeMapRange")
    mask.inputs["From Min"].default_value = 0.01
    mask.inputs["From Max"].default_value = -0.05
    nt.links.new(sep.outputs["Y"], mask.inputs["Value"])

    def tex(img):
        t = N.new("ShaderNodeTexImage")
        t.image = img
        t.interpolation = "Cubic"
        t.extension = "EXTEND"
        nt.links.new(uv.outputs[0], t.inputs["Vector"])
        return t

    th, ta, tr = tex(ih), tex(ia), tex(ir)
    # renk: mevcut taban renge çarpan (maskeli)
    base_link = b.inputs["Base Color"].links[0]
    src = base_link.from_socket
    mixc = N.new("ShaderNodeMix")
    mixc.data_type = "RGBA"
    mixc.blend_type = "MULTIPLY"
    nt.links.new(mask.outputs["Result"], mixc.inputs["Factor"])
    nt.links.new(src, mixc.inputs["A"])
    nt.links.new(ta.outputs["Color"], mixc.inputs["B"])
    nt.links.new(mixc.outputs["Result"], b.inputs["Base Color"])
    # pürüzlülük: maskeli karışım
    old_r = b.inputs["Roughness"].links[0].from_socket if b.inputs["Roughness"].links else None
    mixr = N.new("ShaderNodeMix")
    mixr.data_type = "FLOAT"
    nt.links.new(mask.outputs["Result"], mixr.inputs["Factor"])
    if old_r is not None:
        nt.links.new(old_r, mixr.inputs["A"])
    nt.links.new(tr.outputs["Color"], mixr.inputs["B"])
    nt.links.new(mixr.outputs["Result"], b.inputs["Roughness"])
    # kabartı: mevcut zincirin önüne ek Bump
    old_n = b.inputs["Normal"].links[0].from_socket if b.inputs["Normal"].links else None
    hm = N.new("ShaderNodeMath")
    hm.operation = "MULTIPLY"
    nt.links.new(th.outputs["Color"], hm.inputs[0])
    nt.links.new(mask.outputs["Result"], hm.inputs[1])
    bp = N.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = 0.0006
    nt.links.new(hm.outputs["Value"], bp.inputs["Height"])
    if old_n is not None:
        nt.links.new(old_n, bp.inputs["Normal"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return {"height": ih, "albedo": ia, "rough": ir}


def save_preview(p: HeadParams, path, res=1024):
    """Haritaların PNG önizlemesi (QA raporu için)."""
    height, alb, rough = build_maps(p, res)
    im = bpy.data.images.new("prev", res * 3, res, alpha=False)
    row = np.concatenate([np.stack([height] * 3, -1), np.clip(alb / 1.2, 0, 1), np.stack([rough] * 3, -1)], 1)
    rgba = np.concatenate([row, np.ones(row.shape[:2] + (1,), np.float32)], -1)
    im.pixels.foreach_set(rgba[::-1].ravel())
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
