"""Anatomik baş modeli v2 — tamamen prosedürel (hazır model/görsel yok).

Yöntem
------
1. Kafatası + yüz: yükseklik dilimlerinde süperelips kesitler (W genişlik, F ön derinlik, B ense derinliği).
2. Orta hat profili: antropometrik noktalar (glabella, nasion, pronasale, subnasale, labrale, stomion,
   sulcus mentolabialis, pogonion, menton) üzerinden geçen yumuşak eğri.
3. Yerel anatomik yapılar: burun (sırt, uç, kanatlar, kanat oluğu, delikler), dudaklar (kupid yayı,
   vermilion), nazolabial kıvrım, elmacık, şakak, çene açısı, kaş kemeri.
4. Göz: badem yarık ağdan kesilir, kenar göz küresine sarılarak kalınlıklı kapak oluşturulur.
5. Ağız: dudak açıklığı kesilir, iç dudak yüzeyi ağız boşluğuna uzatılır.
6. Yüz rig'i: shape key'ler (çene, dudak şekilleri, gülümseme, kaş, göz kırpma) + çene/göz kemikleri.

Koordinat: metre, yüz -Y'ye bakar, (0,0,0) baş merkezi; göz hattı z=+0.02.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import materials as M


# ------------------------------------------------------------------ yardımcılar
def interp(table, z):
    """Monoton z tablosunda Catmull-Rom (yumuşak) enterpolasyon."""
    zs = [a for a, _ in table]
    vs = [b for _, b in table]
    if z >= zs[0]:
        return vs[0]
    if z <= zs[-1]:
        return vs[-1]
    for i in range(len(zs) - 1):
        if zs[i] >= z >= zs[i + 1]:
            t = (zs[i] - z) / (zs[i] - zs[i + 1])
            p0 = vs[max(0, i - 1)]
            p1, p2 = vs[i], vs[i + 1]
            p3 = vs[min(len(vs) - 1, i + 2)]
            t2, t3 = t * t, t * t * t
            return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)
    return vs[-1]


def g2(x, z, cx, cz, sx, sz):
    return math.exp(-(((x - cx) / sx) ** 2) - (((z - cz) / sz) ** 2))


def sstep(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def seg_dist(px, pz, ax, az, bx, bz):
    vx, vz = bx - ax, bz - az
    t = max(0.0, min(1.0, ((px - ax) * vx + (pz - az) * vz) / (vx * vx + vz * vz)))
    return math.hypot(px - (ax + t * vx), pz - (az + t * vz)), t


# ------------------------------------------------------------------ parametreler
@dataclass
class HeadParams:
    eye_z: float = 0.02
    eye_x: float = 0.0315
    eye_r: float = 0.0122
    fissure_w: float = 0.0149  # badem yarığın yarı genişliği
    fissure_up: float = 0.0049
    fissure_dn: float = 0.0048
    canthal_tilt: float = 0.0012  # dış köşe yukarı
    mouth_z: float = -0.058
    mouth_w: float = 0.0245
    nose_proj: float = 0.031  # burun ucu çıkıntısı (nasion düzleminden)
    nose_hook: float = 0.0035  # kemerli sırt
    nose_w: float = 0.0175  # kanatlar arası yarı genişlik
    lip_upper: float = 0.0042
    lip_lower: float = 0.0052
    jaw_w: float = 1.0  # çene genişliği çarpanı
    cheek: float = 0.0045
    brow: float = 0.0042
    skin: tuple = (0.50, 0.32, 0.23)
    iris: tuple = (0.06, 0.03, 0.012)
    hair_melanin: float = 0.95


# yükseklik → (yarı genişlik, ön derinlik, ense derinliği)
W_T = [(0.138, 0.0), (0.13, 0.034), (0.118, 0.052), (0.09, 0.07), (0.05, 0.0755), (0.02, 0.0745), (0.0, 0.0735),
       (-0.03, 0.069), (-0.06, 0.0625), (-0.08, 0.054), (-0.1, 0.038), (-0.112, 0.022), (-0.122, 0.006)]
F_T = [(0.138, 0.0), (0.13, 0.035), (0.118, 0.055), (0.09, 0.08), (0.05, 0.091), (0.02, 0.086), (0.0, 0.087),
       (-0.03, 0.089), (-0.06, 0.089), (-0.08, 0.085), (-0.1, 0.082), (-0.112, 0.068), (-0.122, 0.03)]
B_T = [(0.138, 0.0), (0.13, 0.045), (0.118, 0.07), (0.09, 0.095), (0.05, 0.106), (0.02, 0.104), (0.0, 0.098),
       (-0.03, 0.088), (-0.06, 0.07), (-0.08, 0.052), (-0.1, 0.035), (-0.112, 0.022), (-0.122, 0.01)]
# orta hat geniş profil (burun ve dudaklar hariç)
P_T = [(0.1, 0.075), (0.07, 0.088), (0.045, 0.096), (0.035, 0.0985), (0.024, 0.0935), (0.012, 0.091), (0.0, 0.09),
       (-0.034, 0.092), (-0.045, 0.0965), (-0.058, 0.096), (-0.07, 0.094), (-0.081, 0.0885), (-0.097, 0.0975),
       (-0.108, 0.088), (-0.116, 0.068), (-0.122, 0.035)]
# burun çıkıntısı (P_T üzerine) ve yarı genişliği
N_T = [(0.026, 0.0), (0.016, 0.004), (0.004, 0.009), (-0.008, 0.016), (-0.018, 0.024), (-0.025, 0.029),
       (-0.029, 0.026), (-0.033, 0.013), (-0.036, 0.003), (-0.038, 0.0)]
NW_T = [(0.026, 0.0085), (0.01, 0.0092), (-0.01, 0.0105), (-0.022, 0.0115), (-0.03, 0.0135), (-0.038, 0.012)]


class Head:
    """Baş yüzeyi fonksiyonu + yapısal noktalar."""

    def __init__(self, p: HeadParams):
        self.p = p

    def mouth_line(self, x):
        p = self.p
        u = min(1.0, abs(x) / p.mouth_w)
        return p.mouth_z + 0.0012 * u**2  # köşeler hafif yukarı

    def upper_vermilion(self, x):
        """Üst dudak sınırı (kupid yayı)."""
        p = self.p
        ax = abs(x)
        bow = 0.0013 * math.exp(-(((ax - 0.0062) / 0.0042) ** 2)) - 0.0006 * math.exp(-((ax / 0.0025) ** 2))
        return self.mouth_line(x) + (0.0078 + bow) * max(0.0, 1 - (ax / p.mouth_w) ** 2.2) ** 0.6

    def lower_vermilion(self, x):
        p = self.p
        ax = abs(x)
        return self.mouth_line(x) - 0.0098 * max(0.0, 1 - (ax / p.mouth_w) ** 2) ** 0.7

    def point(self, d: Vector) -> Vector:
        p = self.p
        phi = math.asin(max(-1.0, min(1.0, d.z)))
        theta = math.atan2(d.x, -d.y)  # 0 = ön
        z = (0.138 if phi > 0 else 0.124) * math.sin(phi)
        W = interp(W_T, z) * (1 + (p.jaw_w - 1) * sstep(-0.02, -0.09, z))
        F = interp(F_T, z)
        B = interp(B_T, z)
        s, c = math.sin(theta), math.cos(theta)
        n = 2.5 if c > 0 else 2.05
        x = W * math.copysign(abs(s) ** (2 / n), s)
        depth = (F if c > 0 else B) * abs(c) ** (2 / n)
        y = -depth if c > 0 else depth
        if c > 0:  # ön yüz: orta hat profili + anatomik yapılar
            front = c ** 1.2
            dy = self.front_relief(x, z, F) * front
            y -= dy
            x += self.lateral_relief(x, z) * front
        else:
            x += self.lateral_relief(x, z) * max(0.0, 1 + c * 3)
        return Vector((x, y, z))

    def front_relief(self, x, z, F):
        """Ön yüzün taban süperelipse göre ileri (+) / geri (-) kabartısı."""
        p = self.p
        ax = abs(x)
        out = 0.0
        # geniş orta hat profili
        Pb = interp(P_T, z)
        out += (Pb - F) * math.exp(-((x / 0.046) ** 2))
        # kaş kemeri + üst göz çukuru
        out += p.brow * g2(ax, z, 0.03, p.eye_z + 0.021, 0.022, 0.0075)
        # elmacık kemikleri, göz altı oluğu, yanak çukuru
        out += p.cheek * g2(ax, z, 0.046, -0.004, 0.017, 0.014)
        out -= 0.0019 * g2(ax, z, 0.021, p.eye_z - 0.015, 0.009, 0.0035)
        out += 0.0009 * g2(ax, z, p.eye_x + 0.002, p.eye_z - p.fissure_dn - 0.0032, 0.011, 0.0022)  # göz altı torbası
        out -= 0.0036 * g2(ax, z, 0.05, -0.04, 0.013, 0.013)
        # burun
        N = interp(N_T, z)
        if N > 0:
            nw = interp(NW_T, z)
            hook = p.nose_hook * g2(0, z, 0, 0.0, 1, 0.012)
            prof = (N * p.nose_proj / 0.029 + hook)
            out += prof * math.exp(-((ax / nw) ** 2.2))
        # burun ucu: iki tepeli kıkırdak (domal) yapı
        out += 0.0011 * g2(ax, z, 0.0042, -0.0235, 0.0028, 0.0035)
        # burun kanatları + kanat oluğu + delikler
        ala = g2(ax, z, p.nose_w - 0.0025, -0.0295, 0.0058, 0.0055)
        out += 0.0105 * ala
        d_alar = abs(math.hypot((ax - (p.nose_w - 0.0025)) / 0.0072, (z + 0.0295) / 0.0068) - 1.0)
        out -= 0.0016 * math.exp(-((d_alar / 0.18) ** 2)) * sstep(0.004, 0.009, ax)
        out -= 0.006 * g2(ax, z, 0.0072, -0.0335, 0.0036, 0.0017)  # delikler (alttan görünür)
        # philtrum (dudak üstü oluğu) ve kenar sırtları
        out -= 0.0011 * g2(ax, z, 0.0, -0.043, 0.0028, 0.006)
        out += 0.0009 * g2(ax, z, 0.0045, -0.043, 0.0018, 0.006)
        # dudaklar
        mz = self.mouth_line(x)
        if ax < p.mouth_w * 1.15:
            taper = max(0.0, 1 - (ax / (p.mouth_w * 1.05)) ** 2) ** 0.7
            zu, zl = self.upper_vermilion(x), self.lower_vermilion(x)
            if mz <= z <= zu + 0.002:
                t = (z - mz) / max(1e-4, zu - mz)
                out += p.lip_upper * taper * math.sin(math.pi * min(1.0, t * 0.85 + 0.15)) ** 0.7
                out += 0.0007 * taper * math.exp(-(((z - zu) / 0.0007) ** 2))  # beyaz kenar (white roll)
            if zl - 0.002 <= z <= mz:
                t = (mz - z) / max(1e-4, mz - zl)
                out += p.lip_lower * taper * math.sin(math.pi * min(1.0, t * 0.9 + 0.1)) ** 0.6
        out -= 0.0028 * g2(ax, z, p.mouth_w + 0.002, p.mouth_z + 0.0005, 0.0035, 0.004)  # ağız köşeleri
        # nazolabial kıvrım (kanattan ağız köşesine) + yanak dolgunluğu
        dd, _ = seg_dist(ax, z, p.nose_w + 0.002, -0.026, p.mouth_w + 0.007, p.mouth_z - 0.004)
        out -= 0.0016 * math.exp(-((dd / 0.0022) ** 2))
        dd2, _ = seg_dist(ax, z, p.nose_w + 0.006, -0.024, p.mouth_w + 0.011, p.mouth_z - 0.002)
        out += 0.0012 * math.exp(-((dd2 / 0.004) ** 2))
        # çene ucu iki yanlı yapı + dudak altı çukuru
        out += 0.0015 * g2(ax, z, 0.009, -0.099, 0.008, 0.008)
        return out

    def lateral_relief(self, x, z):
        p = self.p
        side = 1 if x >= 0 else -1
        ax = abs(x)
        out = 0.0
        out -= 0.0035 * g2(ax, z, 0.07, 0.045, 0.02, 0.018)  # şakak çukuru
        out += 0.0035 * g2(ax, z, 0.064, 0.0, 0.02, 0.012)  # elmacık kavsi
        out += 0.0042 * g2(ax, z, 0.058, -0.074, 0.016, 0.01) * (p.jaw_w)  # çene açısı (gonion)
        return side * out

    def eye_center(self, side):
        p = self.p
        ex = side * p.eye_x
        d = Vector((ex, -1, p.eye_z)).normalized()
        # yüzey derinliğini bulmak için ışın taraması
        best = None
        for i in range(400):
            th = math.atan2(ex, 1)
            dd = Vector((math.sin(th) * math.cos(0), -math.cos(th), 0)).normalized()
            break
        # basit yaklaşım: taban derinlik + profil
        F = interp(F_T, p.eye_z)
        Pb = interp(P_T, p.eye_z)
        front = F + (Pb - F) * math.exp(-((ex / 0.046) ** 2))
        # kornea tepesi çevredeki deri düzleminin ~3 mm gerisinde
        yc = -(front - 0.0043 - p.eye_r)  # kornea tepesi deri düzleminin ≈4 mm gerisinde
        return Vector((ex, yc, p.eye_z))

    def fissure(self, x, z, side):
        """(x,z) noktası göz yarığı içinde mi? dönüş: (içinde, üst_sınır, alt_sınır, u)."""
        p = self.p
        u = (side * x - p.eye_x) / p.fissure_w  # -1 iç köşe, +1 dış köşe
        if abs(u) >= 1:
            return False, 0, 0, u
        zc = p.eye_z + p.canthal_tilt * u
        up = zc + p.fissure_up * (1 - u * u) ** 0.75 * (1 - 0.18 * u)
        dn = zc - p.fissure_dn * (1 - u * u) ** 0.9 * (1 + 0.1 * u)
        return dn < z < up, up, dn, u


# ------------------------------------------------------------------ inşa
def build_head(name: str, p: HeadParams, segments=(384, 192)):
    H = Head(p)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segments[0], v_segments=segments[1], radius=1.0)
    eyes = {s: H.eye_center(s) for s in (1, -1)}
    # kutupları yüzden uzaklaştır: küre eksenini Z'den X'e çevir (kutuplar kulak altında kalır)
    for v in bm.verts:
        x, y, z = v.co
        v.co = Vector((z, y, -x))
    for v in bm.verts:
        v.co = H.point(v.co.normalized())
    # göz çevresi dokusunu göz küresine sar (kapak yumruları göz küresini izler)
    lidR = p.eye_r + 0.0014
    for v in bm.verts:
        for s, ec in eyes.items():
            dx, dz = v.co.x - ec.x, v.co.z - ec.z
            if v.co.y > 0:
                continue
            e = (dx / 0.02) ** 2 + (dz / 0.0155) ** 2
            if e < 1.0:
                r2 = lidR**2 - dx * dx - dz * dz
                if r2 > 0:
                    target = ec.y - math.sqrt(r2)  # göz küresi üstündeki kapak derisi
                    w = (1 - e) ** 1.4
                    # kaş tarafında yumuşak geçiş, alt kapakta daha sıkı
                    v.co.y = v.co.y * (1 - w) + max(target, v.co.y - 0.012) * w if target > v.co.y else v.co.y * (1 - w * 0.6) + target * w * 0.6
    # üst kapak kıvrımı (supratarsal çizgi)
    for v in bm.verts:
        for s, ec in eyes.items():
            ok, up, dn, u = H.fissure(v.co.x, v.co.z, s)
            if abs(u) < 1.05 and v.co.y < 0:
                crease = up + 0.0045 * max(0.0, 1 - u * u) ** 0.5
                v.co.y += 0.0019 * math.exp(-(((v.co.z - crease) / 0.0012) ** 2)) * max(0, 1 - u * u)

    bm.faces.ensure_lookup_table()
    # --- göz yarıkları
    lid_rings = {}
    for s, ec in eyes.items():
        lid_rings[s] = _cut_and_wrap(bm, None, ec, p.eye_r, H, s)
    # --- ağız açıklığı
    mfaces = []
    for f in bm.faces:
        c = f.calc_center_median()
        if c.y < -0.05 and abs(c.x) < p.mouth_w * 0.97:
            above = [v.co.z > H.mouth_line(v.co.x) for v in f.verts]
            if any(above) and not all(above):  # ağız çizgisini kesen tek yüz sırası (ızgaradan bağımsız)
                mfaces.append(f)
    mouth_ring = _cut_and_extrude_mouth(bm, mfaces, p)

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(ob)
    ob["eye_centers"] = [list(eyes[1]), list(eyes[-1])]
    _skin_tint(ob, H)
    sub = ob.modifiers.new("Subsurf", "SUBSURF")
    sub.levels, sub.render_levels = 1, 1
    ob.data.materials.append(M.skin(f"{name}_skin", p.skin))
    groups = _groups(ob, H, eyes, lid_rings)
    _rig_keys(ob, H, eyes, lid_rings, mouth_ring)
    return ob, H, eyes


def _almond(H, s, x, z):
    """Göz yarığı kutupsal koordinatları: (ρ, α, dx, dz). ρ=1 yarık sınırı."""
    p = H.p
    dx = s * x - p.eye_x
    zc = p.eye_z + p.canthal_tilt * max(-1.0, min(1.0, dx / p.fissure_w))
    dz = z - zc
    h = p.fissure_up * (1 - 0.18 * dx / p.fissure_w) if dz >= 0 else p.fissure_dn * (1 + 0.1 * dx / p.fissure_w)
    X, Z = dx / p.fissure_w, dz / h
    rho = math.hypot(X, Z)
    # köşeler (kantus) daha sivri: yatay eksende ρ'yu düşür
    a = math.atan2(Z, X)
    rho /= 1 + 0.12 * abs(math.cos(a)) ** 6
    return rho, a, X, Z, h, zc


def _cut_and_wrap(bm, faces, ec, R, H=None, side=1):
    """Göz yarığını aç: kutupsal yeniden eşleme (katlanmasız), kenarı göz küresine sar, iç kapak yüzeyi uzat."""
    p = H.p
    RHO_OUT = 1.9
    region = [v for v in bm.verts if v.co.y < 0 and abs(side * v.co.x - p.eye_x) < p.fissure_w * 2.2 and abs(v.co.z - p.eye_z) < 0.02]
    info = {v: _almond(H, side, v.co.x, v.co.z) for v in region}
    kill = [f for f in bm.faces if all(v in info and info[v][0] < 1.0 for v in f.verts) or (all(v in info for v in f.verts) and sum(info[v][0] for v in f.verts) / len(f.verts) < 1.0)]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.verts.ensure_lookup_table()
    alive = [v for v in region if v.is_valid and v.link_faces]
    rim = [v for v in alive if v.is_boundary]
    # açı kutularında sınırın en küçük ρ değeri
    NB = 48
    bins = [None] * NB
    for v in rim:
        rho, a = info[v][0], info[v][1]
        k = int((a + math.pi) / math.tau * NB) % NB
        bins[k] = rho if bins[k] is None else min(bins[k], rho)
    for _ in range(NB):
        for k in range(NB):
            if bins[k] is None:
                bins[k] = bins[(k - 1) % NB] if bins[(k - 1) % NB] is not None else bins[(k + 1) % NB]
    bins = [b if b is not None else 1.0 for b in bins]

    def rmin(a):
        f = (a + math.pi) / math.tau * NB - 0.5
        k0 = int(math.floor(f)) % NB
        t = f - math.floor(f)
        return bins[k0] * (1 - t) + bins[(k0 + 1) % NB] * t

    Rr = R + 0.0011
    Rl = R + 0.0016
    for v in alive:
        rho, a, X, Z, h, zc = info[v]
        if rho >= RHO_OUT:
            continue
        r0 = min(rmin(a), RHO_OUT - 0.05)
        new = 1.0 if v.is_boundary else 1.0 + (rho - r0) / (RHO_OUT - r0) * (RHO_OUT - 1.0)
        new = max(new, 1.0)
        # yeni ρ'dan (x,z) geri kur
        k = 1 + 0.12 * abs(math.cos(a)) ** 6
        Xn, Zn = math.cos(a) * new * k, math.sin(a) * new * k
        dxn = Xn * p.fissure_w
        hz = p.fissure_up * (1 - 0.18 * Xn) if Zn >= 0 else p.fissure_dn * (1 + 0.1 * Xn)
        v.co.x = side * (p.eye_x + dxn)
        v.co.z = p.eye_z + p.canthal_tilt * max(-1.0, min(1.0, Xn)) + Zn * hz
        dx, dz = v.co.x - ec.x, v.co.z - ec.z
        if v.is_boundary:
            r2 = Rr * Rr - dx * dx - dz * dz
            if r2 > 0:
                v.co.y = ec.y - math.sqrt(r2)
        else:
            w = max(0.0, 1 - (new - 1.0) / 0.7) ** 1.3
            r2 = Rl * Rl - dx * dx - dz * dz
            if r2 > 0 and w > 0:
                v.co.y = v.co.y * (1 - w) + (ec.y - math.sqrt(r2)) * w
    edges = [e for e in bm.edges if e.is_boundary and all(v in info for v in e.verts)]
    ret = bmesh.ops.extrude_edge_only(bm, edges=edges)
    new_v = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    for v in new_v:
        dn = (v.co - ec).normalized()
        back = (dn + Vector((0, 0.55, 0))).normalized()
        v.co = ec + back * (R + 0.0002)
    ret2 = bmesh.ops.extrude_edge_only(bm, edges=[g for g in ret["geom"] if isinstance(g, bmesh.types.BMEdge)])
    for v in [g for g in ret2["geom"] if isinstance(g, bmesh.types.BMVert)]:
        d = (v.co - ec).normalized()
        v.co = ec + (d + Vector((0, 0.7, 0))).normalized() * (R * 0.92)
    return {"rim_co": [v.co.copy() for v in rim]}


def _near(e, c, r):
    return all((v.co - c).length < r for v in e.verts)


def _cut_and_extrude_mouth(bm, faces, p):
    if not faces:
        return {}
    bmesh.ops.delete(bm, geom=faces, context="FACES")
    c = Vector((0, -0.09, p.mouth_z))
    edges = [e for e in bm.edges if e.is_boundary and all(abs(v.co.x) < p.mouth_w * 1.2 and abs(v.co.z - p.mouth_z) < 0.008 and v.co.y < -0.06 for v in e.verts)]
    H_ = Head(p)
    for v in {v for e in edges for v in e.verts}:
        mz = H_.mouth_line(v.co.x)
        v.co.z = mz + (0.00012 if v.co.z > mz else -0.00012)
    ret = bmesh.ops.extrude_edge_only(bm, edges=edges)
    nv = [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]
    for v in nv:
        v.co.y += 0.006
        v.co.z += (p.mouth_z - v.co.z) * 0.25
        v.co.x *= 0.96
    ret2 = bmesh.ops.extrude_edge_only(bm, edges=[g for g in ret["geom"] if isinstance(g, bmesh.types.BMEdge)])
    for v in [g for g in ret2["geom"] if isinstance(g, bmesh.types.BMVert)]:
        v.co.y += 0.008
        v.co.z += (0.004 if v.co.z > p.mouth_z else -0.004)
        v.co.x *= 0.92
    return {"edges": len(edges)}


def _skin_tint(ob, H: Head):
    p = H.p
    me = ob.data
    a = me.color_attributes.new("skin_tint", "FLOAT_COLOR", "POINT")
    for i, v in enumerate(me.vertices):
        x, y, z = v.co
        ax = abs(x)
        r = g = b = 1.0
        # kılcal kızarıklık: yanaklar, burun, kulak önü
        red = 0.55 * g2(ax, z, 0.042, -0.012, 0.018, 0.018) + 0.7 * g2(ax, z, 0.0, -0.022, 0.011, 0.018) + 0.25 * g2(ax, z, 0.0, 0.05, 0.03, 0.02)
        r, g, b = r + 0.02 * red, g - 0.07 * red, b - 0.06 * red
        # dudak (vermilion)
        if ax < p.mouth_w * 1.05 and H.lower_vermilion(x) - 0.0008 < z < H.upper_vermilion(x) + 0.0006 and y < -0.07:
            k = max(0.0, 1 - (ax / (p.mouth_w * 1.05)) ** 6)
            r, g, b = r - 0.2 * k, g - 0.46 * k, b - 0.38 * k
        # göz altı mor-kahve geçiş, kapaklarda hafif pembelik
        under = g2(ax, z, p.eye_x - 0.003, p.eye_z - 0.011, 0.012, 0.005)
        r, g, b = r - 0.1 * under, g - 0.14 * under, b - 0.06 * under
        lid = g2(ax, z, p.eye_x, p.eye_z + 0.007, 0.013, 0.004)
        r, g, b = r + 0.02 * lid, g - 0.06 * lid, b - 0.04 * lid
        # sakal gölgesi (kökler)
        stub = sstep(-0.028, -0.055, z) * (1.0 if y < 0 else 0.5) * (1 - g2(ax, z, 0, H.mouth_line(x), 0.026, 0.01))
        r, g, b = r - 0.18 * stub, g - 0.18 * stub, b - 0.14 * stub
        # alın: güneş görmeyen sarık altı daha açık
        top = sstep(0.06, 0.09, z)
        r, g, b = r + 0.04 * top, g + 0.04 * top, b + 0.04 * top
        a.data[i].color = (r, g, b, 1)


def _groups(ob, H: Head, eyes, lid_rings):
    p = H.p
    me = ob.data
    G = {k: ob.vertex_groups.new(name=k) for k in ("beard", "beard_len", "moustache", "brow_L", "brow_R", "lash_L", "lash_R", "sideburn")}
    for v in me.vertices:
        x, y, z = v.co
        ax = abs(x)
        front = y < 0
        mz = H.mouth_line(x)
        # sakal: yanak çizgisinin altı, dudaklar hariç, çene altı dahil
        cheek_line = -0.026 - 0.012 * math.exp(-((ax - 0.04) / 0.02) ** 2) + 0.0025 * math.sin(ax * 900) * math.sin(z * 700 + 1.3)
        w = sstep(cheek_line + 0.004, cheek_line - 0.006, z) * (1 if (front or z < -0.09) else sstep(0.03, 0.0, y))
        w *= 1 - min(1.0, 1.7 * g2(ax, z, 0, mz, p.mouth_w * 1.08, 0.0085))
        w *= 1 - 0.55 * g2(ax, z, 0.0, mz - 0.017, 0.007, 0.004)  # dudak altı (soul patch seyrek)
        if w > 0.03:
            G["beard"].add([v.index], w, "REPLACE")
            ln = 0.55 + 0.45 * sstep(-0.05, -0.1, z) * sstep(0.05, 0.015, ax)  # çene ucu daha uzun
            G["beard_len"].add([v.index], ln, "REPLACE")
        mw = g2(ax, z, 0.011, H.upper_vermilion(x) + 0.006, 0.019, 0.0042) * (1 - g2(ax, z, 0, -0.045, 0.0035, 0.004) * 0.5) if front and y < -0.07 else 0
        if mw > 0.05:
            G["moustache"].add([v.index], mw, "REPLACE")
        sb = sstep(0.064, 0.072, ax) * sstep(-0.035, -0.015, z) * sstep(0.06, 0.03, z) * (1 if -0.03 < y < 0.03 else 0)
        if sb > 0.05:
            G["sideburn"].add([v.index], sb, "REPLACE")
        bw = 0.0
        if front:
            u = (ax - 0.011) / 0.04
            if 0 <= u <= 1:
                zc = p.eye_z + 0.0175 + 0.006 * math.sin(math.pi * min(1, u * 1.2)) * 0.6 - 0.003 * u
                bw = math.exp(-(((z - zc) / (0.0032 * (1.2 - 0.6 * u))) ** 2)) * (1 - u**3)
        if bw > 0.12:
            G["brow_L" if x > 0 else "brow_R"].add([v.index], bw, "REPLACE")
    # kirpikler: üst kapak kenarı köşeleri
    for s, ec in eyes.items():
        for v in me.vertices:
            d = v.co - ec
            if abs(d.length - (p.eye_r + 0.0011)) > 0.00012 or v.co.y > ec.y:
                continue
            u = (s * v.co.x - p.eye_x) / p.fissure_w
            if abs(u) > 0.92:
                continue
            zc = p.eye_z + p.canthal_tilt * u
            up = zc + p.fissure_up * (1 - u * u) ** 0.75 * (1 - 0.18 * u)
            if abs(v.co.z - up) < 0.0005:  # yalnızca üst kapak kenarı halkası
                G["lash_L" if s > 0 else "lash_R"].add([v.index], 0.6 + 0.4 * (1 - abs(u)), "REPLACE")
    return G


JAW_PIVOT = Vector((0.0, 0.012, -0.006))


def _rig_keys(ob, H: Head, eyes, lid_rings, mouth_ring):
    p = H.p
    me = ob.data
    ob.shape_key_add(name="Basis")
    base = [v.co.copy() for v in me.vertices]

    def key(name, fn):
        k = ob.shape_key_add(name=name, from_mix=False)
        for i, co in enumerate(base):
            k.data[i].co = fn(co.copy())
        return k

    def near_mouth(co, sx=0.034, sz=0.022):
        return g2(abs(co.x), co.z, 0.0, p.mouth_z, sx, sz) * (1 if co.y < -0.04 else 0)

    def jaw(co):
        mz = H.mouth_line(co.x)
        below = sstep(mz + 0.0003, mz - 0.0003, co.z)
        lat = max(sstep(p.mouth_w * 1.3, p.mouth_w * 0.55, abs(co.x)), sstep(mz - 0.004, mz - 0.022, co.z))
        w = below * lat * sstep(0.085, 0.055, abs(co.x)) * (1 if co.y < 0.03 else 0.0)
        w = max(w, sstep(-0.09, -0.11, co.z) * (1 if co.y < 0.05 else 0))
        if co.z > mz and abs(co.x) < p.mouth_w and co.y < -0.07:  # üst dudak hafifçe kalkar
            co = co.copy()
            co.z += 0.0009 * sstep(p.mouth_w, 0.3 * p.mouth_w, abs(co.x)) * sstep(mz + 0.009, mz, co.z)
        R = Matrix.Rotation(math.radians(15) * w, 3, "X")
        out = JAW_PIVOT + R @ (co - JAW_PIVOT)
        # yanak gerilmesi
        out.y += 0.001 * w * (abs(co.x) / 0.06)
        return out

    key("jaw_open", jaw)

    def rnd(co):
        w = near_mouth(co)
        co.x *= 1 - 0.34 * w
        co.y -= 0.007 * w * (1 - min(1, abs(co.z - p.mouth_z) / 0.02))
        return co

    key("lips_round", rnd)

    def wide(co):
        w = near_mouth(co, 0.04, 0.014)
        co.x *= 1 + 0.15 * w
        co.y += 0.0018 * w
        return co

    key("lips_wide", wide)

    def press(co):
        w = near_mouth(co, 0.03, 0.007)
        mz = H.mouth_line(co.x)
        co.z += (-0.0011 if co.z > mz else 0.0011) * w
        co.y -= 0.0008 * w
        return co

    key("lips_press", press)

    for s, tag in ((1, "L"), (-1, "R")):
        def smile(co, s=s):
            if co.x * s <= 0:
                return co
            w = g2(abs(co.x), co.z, p.mouth_w, p.mouth_z, 0.014, 0.012) * (1 if co.y < -0.04 else 0)
            co.z += 0.0035 * w
            co.x += s * 0.003 * w
            co.y += 0.0012 * w
            ch = g2(abs(co.x), co.z, 0.045, -0.02, 0.014, 0.014)
            co.y -= 0.002 * ch
            co.z += 0.0015 * ch
            return co

        key(f"smile_{tag}", smile)

        ec = eyes[s]

        def blink(co, s=s, ec=ec):
            d = co - ec
            if co.x * s <= 0 or d.length > 0.026 or co.y > ec.y + 0.004:
                return co
            ok, up, dn, u = H.fissure(co.x, co.z, s)
            if abs(u) > 1.15:
                return co
            # üst kapak: göz küresi merkezi etrafında aşağı döner; alt kapak hafif yukarı
            span_up = max(0.0, 1 - max(0.0, co.z - up) / 0.009)
            if co.z >= ec.z + p.canthal_tilt * u - 0.0005:
                ang = math.radians(52) * span_up * max(0.0, 1 - u * u) ** 0.4
                R = Matrix.Rotation(ang, 3, "X")
            else:
                span_dn = max(0.0, 1 - max(0.0, dn - co.z) / 0.006)
                R = Matrix.Rotation(-math.radians(9) * span_dn * max(0.0, 1 - u * u) ** 0.5, 3, "X")
            return ec + R @ d

        key(f"blink_{tag}", blink)

    def brow_up(co):
        w = g2(abs(co.x), co.z, 0.03, p.eye_z + 0.025, 0.032, 0.014) * (1 if co.y < 0 else 0)
        co.z += 0.004 * w
        return co

    key("brow_raise", brow_up)

    def frown(co):
        w = g2(abs(co.x), co.z, 0.015, p.eye_z + 0.019, 0.014, 0.01) * (1 if co.y < 0 else 0)
        co.z -= 0.0026 * w
        co.x *= 1 - 0.09 * w
        co.y -= 0.0008 * w
        return co

    key("brow_frown", frown)
    # Blender 5: yeni shape key'ler 1.0 ile doğar — nötr poz için hepsini sıfırla
    for kb in ob.data.shape_keys.key_blocks[1:]:
        kb.value = 0.0


# ------------------------------------------------------------------ gözler, ağız içi, kulaklar
def build_eyes(head, H: Head, eyes, parent):
    p = H.p
    out = []
    for s, ec in eyes.items():
        tag = "L" if s > 0 else "R"
        bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=48, radius=1.0, location=ec)
        e = bpy.context.object
        e.name = f"eye_{tag}"
        e.scale = (p.eye_r,) * 3
        bpy.ops.object.shade_smooth()
        e.data.materials.append(M.eye(iris=p.iris))
        # kornea çıkıntısı: ön kutupta hafif şişkin şeffaf kabuk
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=48, radius=1.0)
        for v in bm.verts:
            fr = max(0.0, -v.co.y)
            if fr > 0.86:
                v.co *= 1 + 0.035 * ((fr - 0.86) / 0.14) ** 1.5
            v.co *= 1.004
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > -0.55], context="VERTS")  # sadece ön kubbe
        cm = bpy.data.meshes.new("cornea")
        bm.to_mesh(cm)
        bm.free()
        for poly in cm.polygons:
            poly.use_smooth = True
        co = bpy.data.objects.new(f"cornea_{tag}", cm)
        bpy.context.collection.objects.link(co)
        co.data.materials.append(M.cornea())
        co.visible_shadow = False  # göz küresini karartmasın
        co.parent = e
        e.parent = parent
        u = -0.96
        cx = s * (p.eye_x + u * p.fissure_w)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=1.0, location=(cx + s * 0.0012, ec.y - p.eye_r * 0.78, p.eye_z - 0.0004))
        car = bpy.context.object
        car.name = f"caruncle_{tag}"
        car.scale = (0.0016, 0.0013, 0.0019)
        bpy.ops.object.shade_smooth()
        cm2 = M.NB("Caruncle")
        cm2.bsdf(**{"Base Color": (0.62, 0.28, 0.27, 1), "Roughness": 0.18, "Subsurface Weight": 0.5, "Subsurface Scale": 0.002, "Coat Weight": 0.6})
        car.data.materials.append(cm2.mat)
        car.parent = parent
        e.rotation_mode = "XYZ"
        out.append(e)
    return out


def build_mouth(H: Head, parent):
    p = H.p
    objs = {}
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1, location=(0, -0.072, p.mouth_z - 0.004))
    cav = bpy.context.object
    cav.scale = (0.027, 0.022, 0.017)
    cav.name = "mouth_cavity"
    m = M.NB("MouthInside")
    m.bsdf(**{"Base Color": (0.16, 0.035, 0.035, 1), "Roughness": 0.35, "Subsurface Weight": 0.4, "Subsurface Scale": 0.003})
    cav.data.materials.append(m.mat)
    objs["cavity"] = cav
    tm = M.NB("Teeth")
    tm.bsdf(**{"Base Color": (0.8, 0.74, 0.62, 1), "Roughness": 0.22, "Subsurface Weight": 0.35, "Subsurface Scale": 0.002, "Coat Weight": 0.3})
    for nm, dz in (("teeth_upper", 0.0032), ("teeth_lower", -0.0042)):
        bm = bmesh.new()
        for i in range(16):  # tek tek dişler kemerde
            a = (i - 7.5) / 7.5 * 1.05
            w = 0.0042 if abs(i - 7.5) < 2 else 0.0036
            mat = Matrix.Translation((math.sin(a) * 0.021, -math.cos(a) * 0.017 + 0.0, 0)) @ Matrix.Rotation(-a, 4, "Z")
            res = bmesh.ops.create_cube(bm, size=1.0, matrix=mat @ Matrix.Diagonal((w, 0.0035, 0.0085, 1)))
        me = bpy.data.meshes.new(nm)
        bm.to_mesh(me)
        bm.free()
        t = bpy.data.objects.new(nm, me)
        bpy.context.collection.objects.link(t)
        t.location = (0, -0.068, p.mouth_z + dz + (0.0 if dz > 0 else 0.0))
        bv = t.modifiers.new("b", "BEVEL")
        bv.width, bv.segments = 0.0012, 3
        sb = t.modifiers.new("s", "SUBSURF")
        sb.levels = sb.render_levels = 1
        t.data.materials.append(tm.mat)
        objs[nm] = t
    for o in objs.values():
        o.parent = parent
    return objs


def build_ears(H: Head, parent, skin_mat):
    """Kulak: kıvrık kenar (helix), iç sırt (antiheliks), çukur (konka), tragus, kulak memesi."""
    out = []
    for s in (1, -1):
        bm = bmesh.new()
        nu, nv = 48, 64
        grid = []
        for i in range(nu + 1):
            row = []
            for j in range(nv + 1):
                a = j / nv * 2 * math.pi
                r = i / nu
                # kulak silüeti: üstte geniş, altta memeye daralır
                hx = 0.0165 * (1 - 0.18 * math.sin(a)) if math.sin(a) > -0.2 else 0.0165 * (0.82 + 0.25 * math.cos(a) ** 2)
                hy = 0.031
                px, pz = math.cos(a) * hx * r, math.sin(a) * hy * r + 0.002
                # derinlik (kafadan dışa)
                rim = math.exp(-(((r - 0.92) / 0.07) ** 2)) * 0.0042
                anti = math.exp(-(((r - 0.62) / 0.09) ** 2)) * 0.0026 * (1 if math.sin(a) > -0.6 else 0.3)
                concha = -0.0045 * math.exp(-((px + 0.003) ** 2 / 0.006**2 + (pz + 0.004) ** 2 / 0.009**2))
                tragus = 0.003 * math.exp(-((px + 0.012) ** 2 / 0.003**2 + (pz + 0.003) ** 2 / 0.004**2))
                lobe = 0.0015 * math.exp(-((pz + 0.026) ** 2 / 0.006**2))
                depth = 0.004 + rim + anti + concha + tragus + lobe - 0.004 * (1 - r) ** 2
                row.append(bm.verts.new((depth, px, pz)))
            grid.append(row)
        for i in range(nu):
            for j in range(nv):
                if i == 0:
                    bm.faces.new((grid[0][0], grid[1][j], grid[1][(j + 1) % (nv + 1)])) if j < nv else None
                else:
                    bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        me = bpy.data.meshes.new("ear")
        bm.to_mesh(me)
        bm.free()
        for poly in me.polygons:
            poly.use_smooth = True
        e = bpy.data.objects.new(f"ear_{'L' if s > 0 else 'R'}", me)
        bpy.context.collection.objects.link(e)
        sol = e.modifiers.new("solid", "SOLIDIFY")
        sol.thickness = 0.0032
        sol.offset = -1
        sub = e.modifiers.new("sub", "SUBSURF")
        sub.levels = sub.render_levels = 1
        e.location = (s * (interp(W_T, 0.002) - 0.006), 0.012, H.p.eye_z - 0.022)
        e.rotation_euler = (math.radians(-6), 0, math.radians(-14 * s) + (0 if s > 0 else math.pi))
        e.data.materials.append(skin_mat)
        from .human import ensure_tint

        ensure_tint(e, (1.0, 0.9, 0.88))
        e.parent = parent
        out.append(e)
    return out


def key_blinks(head, frames):
    keys = head.data.shape_keys.key_blocks
    for tag in ("L", "R"):
        k = keys[f"blink_{tag}"]
        k.value = 0
        k.keyframe_insert("value", frame=1)
        for f in frames:
            for df, val in ((0, 0.0), (2, 1.0), (3, 1.0), (6, 0.0)):
                k.value = val
                k.keyframe_insert("value", frame=f + df)
