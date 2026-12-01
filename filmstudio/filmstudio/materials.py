"""Fiziksel tabanlı (PBR) prosedürel malzeme kütüphanesi — doku dosyası gerektirmez."""
from __future__ import annotations

import bpy


class NB:
    """Küçük düğüm (node) kurucu yardımcı."""

    def __init__(self, name: str):
        self.mat = bpy.data.materials.new(name)
        self.mat.use_nodes = True
        self.nt = self.mat.node_tree
        self.nt.nodes.clear()
        self.out = self.n("ShaderNodeOutputMaterial", (900, 0))

    def n(self, kind, loc=(0, 0), **inputs):
        node = self.nt.nodes.new(kind)
        node.location = loc
        for k, v in inputs.items():
            if k in node.inputs:
                node.inputs[k].default_value = v
            else:
                setattr(node, k, v)
        return node

    def link(self, a, out, b, inp):
        self.nt.links.new(a.outputs[out], b.inputs[inp])

    def bsdf(self, **kw):
        b = self.n("ShaderNodeBsdfPrincipled", (500, 0), **kw)
        self.link(b, "BSDF", self.out, "Surface")
        return b

    def noise(self, scale=5.0, detail=6.0, rough=0.55, loc=(-600, 0), coords="Object"):
        tc = self.n("ShaderNodeTexCoord", (loc[0] - 250, loc[1]))
        nz = self.n("ShaderNodeTexNoise", loc, Scale=scale, Detail=detail, Roughness=rough)
        self.link(tc, coords, nz, "Vector")
        return nz

    def ramp(self, src, out, stops, loc=(-300, 0)):
        r = self.n("ShaderNodeValToRGB", loc)
        cr = r.color_ramp
        cr.elements[0].position, cr.elements[0].color = stops[0][0], (*stops[0][1], 1)
        cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*stops[-1][1], 1)
        for p, c in stops[1:-1]:
            e = cr.elements.new(p)
            e.color = (*c, 1)
        self.link(src, out, r, "Fac")
        return r

    def bump(self, src, out, strength=0.1, distance=0.002, loc=(200, -300)):
        b = self.n("ShaderNodeBump", loc, Strength=strength, Distance=distance)
        self.link(src, out, b, "Height")
        return b


def skin(name="Skin", tone=(0.52, 0.33, 0.24), sss=0.28):
    """Gerçekçi cilt: alt yüzey saçılımı, kılcal damar kızarıklığı (köşe rengi), gözenek kabartısı."""
    m = NB(name)
    b = m.bsdf(**{"Subsurface Weight": sss, "Subsurface Scale": 0.007, "Roughness": 0.55, "Specular IOR Level": 0.28})
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.38, 0.22)
    attr = m.n("ShaderNodeAttribute", (-700, 250), attribute_name="skin_tint")
    base = m.n("ShaderNodeRGB", (-700, 450))
    base.outputs[0].default_value = (*tone, 1)
    mix = m.n("ShaderNodeMix", (-250, 350), data_type="RGBA", blend_type="MULTIPLY")
    mix.inputs["Factor"].default_value = 1.0
    m.link(base, 0, mix, "A")
    m.link(attr, "Color", mix, "B")
    # ince renk dalgalanması
    nz = m.noise(scale=28, detail=6, rough=0.6, loc=(-700, -50))  # orta ölçekli lekelenme
    mix2 = m.n("ShaderNodeMix", (0, 300), data_type="RGBA", blend_type="OVERLAY")
    mix2.inputs["Factor"].default_value = 0.2
    m.link(mix, "Result", mix2, "A")
    m.link(nz, "Color", mix2, "B")
    m.link(mix2, "Result", b, "Base Color")
    m.link(mix2, "Result", b, "Subsurface Radius") if False else None
    # gözenekler + pürüzlülük değişimi
    pores = m.n("ShaderNodeTexVoronoi", (-500, -350), Scale=900.0)
    tc = m.n("ShaderNodeTexCoord", (-750, -350))
    m.link(tc, "Object", pores, "Vector")
    fine = m.noise(scale=420, detail=8, loc=(-500, -600))
    add = m.n("ShaderNodeMath", (-250, -450), operation="ADD")
    m.link(pores, "Distance", add, 0)
    m.link(fine, "Fac", add, 1)
    mid = m.noise(scale=55, detail=5, loc=(-500, -800))
    add2 = m.n("ShaderNodeMath", (-120, -520), operation="MULTIPLY_ADD")
    add2.inputs[1].default_value = 0.6
    m.link(mid, "Fac", add2, 0)
    m.link(add, "Value", add2, 2)
    bump = m.bump(add2, "Value", strength=0.3, distance=0.0005)
    m.link(bump, "Normal", b, "Normal")
    rr = m.ramp(fine, "Fac", [(0.3, (0.44, 0.44, 0.44)), (0.7, (0.62, 0.62, 0.62))], loc=(-250, -150))
    m.link(rr, "Color", b, "Roughness")
    return m.mat


def eye(name="Eye", iris=(0.09, 0.045, 0.02)):
    """Göz küresi: sklera + iris + gözbebeği (Object koordinatlarında -Y ön)."""
    m = NB(name)
    b = m.bsdf(Roughness=0.25, **{"Subsurface Weight": 0.15, "Subsurface Scale": 0.002})
    tc = m.n("ShaderNodeTexCoord", (-900, 0))
    sep = m.n("ShaderNodeSeparateXYZ", (-700, 0))
    m.link(tc, "Object", sep, "Vector")
    # gözbebeği merkezine uzaklık: sqrt(x²+z²)/r
    vec = m.n("ShaderNodeCombineXYZ", (-500, 0))
    m.link(sep, "X", vec, "X")
    m.link(sep, "Z", vec, "Y")
    ln = m.n("ShaderNodeVectorMath", (-320, 0), operation="LENGTH")
    m.link(vec, "Vector", ln, 0)
    front = m.n("ShaderNodeMath", (-320, -200), operation="LESS_THAN")
    front.inputs[1].default_value = 0.0
    m.link(sep, "Y", front, 0)
    r = m.ramp(ln, "Value", [(0.0, (0.0, 0.0, 0.0)), (0.15, (0.0, 0.0, 0.0)), (0.18, tuple(c * 1.6 for c in iris)), (0.32, iris), (0.44, tuple(c * 0.55 for c in iris)), (0.48, (0.025, 0.018, 0.012)), (0.53, (0.66, 0.6, 0.55)), (1.0, (0.72, 0.64, 0.6))], loc=(-120, 0))
    # iris lifleri: açıya bağlı 1B gürültü (radyal çizgiler)
    ang = m.n("ShaderNodeMath", (-500, -400), operation="ARCTAN2")
    m.link(sep, "Z", ang, 0)
    m.link(sep, "X", ang, 1)
    fib = m.n("ShaderNodeTexNoise", (-320, -400), noise_dimensions="1D", Scale=38.0, Detail=4.0)
    m.link(ang, "Value", fib, "W")
    band = m.n("ShaderNodeMapRange", (-320, -600), **{"From Min": 0.16, "From Max": 0.46})
    m.link(ln, "Value", band, "Value")
    bandm = m.n("ShaderNodeMath", (-120, -600), operation="PINGPONG")
    bandm.inputs[1].default_value = 0.5
    m.link(band, "Result", bandm, 0)
    fibmul = m.n("ShaderNodeMath", (60, -450), operation="MULTIPLY")
    m.link(fib, "Fac", fibmul, 0)
    m.link(bandm, "Value", fibmul, 1)
    irisd = m.n("ShaderNodeMix", (200, -100), data_type="RGBA", blend_type="OVERLAY")
    m.link(fibmul, "Value", irisd, "Factor")
    m.link(r, "Color", irisd, "A")
    irisd.inputs["B"].default_value = (0.85, 0.65, 0.38, 1)
    fibmul.inputs[1].default_value = 1.0
    boost = m.n("ShaderNodeMath", (120, -300), operation="MULTIPLY")
    boost.inputs[1].default_value = 1.7
    m.link(fibmul, "Value", boost, 0)
    m.link(boost, "Value", irisd, "Factor")
    # sklera: kenarlara doğru hafif kırmızımsı/sarımsı
    scl = m.ramp(ln, "Value", [(0.5, (0.55, 0.48, 0.43)), (0.85, (0.52, 0.4, 0.37))], loc=(-120, 250))
    mix = m.n("ShaderNodeMix", (200, 100), data_type="RGBA")
    m.link(front, "Value", mix, "Factor")
    mix.inputs["A"].default_value = (0.5, 0.42, 0.38, 1)
    sclmix = m.n("ShaderNodeMix", (380, 150), data_type="RGBA")
    lim = m.n("ShaderNodeMath", (200, 300), operation="GREATER_THAN")
    lim.inputs[1].default_value = 0.5
    m.link(ln, "Value", lim, 0)
    m.link(lim, "Value", sclmix, "Factor")
    m.link(irisd, "Result", sclmix, "A")
    m.link(scl, "Color", sclmix, "B")
    m.link(sclmix, "Result", mix, "B")
    m.link(mix, "Result", b, "Base Color")
    return m.mat


def cornea(name="Cornea"):
    m = NB(name)
    m.bsdf(**{"Transmission Weight": 1.0, "Roughness": 0.0, "IOR": 1.376, "Base Color": (1, 1, 1, 1)})
    return m.mat


def hair(name="Hair", melanin=0.92, redness=0.25, roughness=0.32):
    m = NB(name)
    h = m.n("ShaderNodeBsdfHairPrincipled", (500, 0), parametrization="MELANIN")
    h.inputs["Melanin"].default_value = melanin
    h.inputs["Melanin Redness"].default_value = redness
    h.inputs["Roughness"].default_value = roughness
    h.inputs["Radial Roughness"].default_value = 0.4
    if "Random Roughness" in h.inputs:
        h.inputs["Random Roughness"].default_value = 0.3
    if "Random Color" in h.inputs:  # tel tel melanin farkı
        h.inputs["Random Color"].default_value = 0.14
    m.link(h, 0, m.out, "Surface")
    return m.mat


def fabric(name="Fabric", color=(0.25, 0.02, 0.03), sheen=0.6, roughness=0.75, weave=280.0, pattern=None, pattern_scale=14.0, pattern_strength=1.0):
    """Kumaş: dokuma kabartısı + yumuşak parlaklık (sheen). pattern='brocade' altın desen ekler."""
    m = NB(name)
    b = m.bsdf(Roughness=roughness, **{"Sheen Weight": sheen, "Sheen Roughness": 0.35, "Specular IOR Level": 0.25})
    tc = m.n("ShaderNodeTexCoord", (-1100, 0))
    wave1 = m.n("ShaderNodeTexWave", (-850, -300), wave_type="BANDS", bands_direction="X", Scale=weave, Distortion=0.0)
    wave2 = m.n("ShaderNodeTexWave", (-850, -500), wave_type="BANDS", bands_direction="Y", Scale=weave, Distortion=0.0)
    m.link(tc, "Object", wave1, "Vector")
    m.link(tc, "Object", wave2, "Vector")
    mul = m.n("ShaderNodeMath", (-600, -400), operation="MULTIPLY")
    m.link(wave1, "Fac", mul, 0)
    m.link(wave2, "Fac", mul, 1)
    bump = m.bump(mul, "Value", strength=0.12, distance=0.0008)
    m.link(bump, "Normal", b, "Normal")
    nz = m.noise(scale=6, detail=3, loc=(-850, 200))
    base = m.ramp(nz, "Fac", [(0.35, tuple(c * 0.75 for c in color)), (0.65, color)], loc=(-600, 200))
    col_out = (base, "Color")
    if pattern == "brocade":
        vor = m.n("ShaderNodeTexVoronoi", (-850, 500), Scale=pattern_scale, feature="DISTANCE_TO_EDGE")
        m.link(tc, "Object", vor, "Vector")
        mask = m.n("ShaderNodeMath", (-600, 500), operation="LESS_THAN")
        mask.inputs[1].default_value = 0.035
        m.link(vor, "Distance", mask, 0)
        mask_s = m.n("ShaderNodeMath", (-450, 500), operation="MULTIPLY")
        mask_s.inputs[1].default_value = pattern_strength
        m.link(mask, "Value", mask_s, 0)
        mask = mask_s
        mix = m.n("ShaderNodeMix", (-300, 300), data_type="RGBA")
        m.link(mask, "Value", mix, "Factor")
        m.link(base, "Color", mix, "A")
        mix.inputs["B"].default_value = (0.55, 0.38, 0.12, 1)
        met = m.n("ShaderNodeMath", (-300, 0), operation="MULTIPLY")
        met.inputs[1].default_value = 0.85
        m.link(mask, "Value", met, 0)
        m.link(met, "Value", b, "Metallic")
        col_out = (mix, "Result")
    m.link(col_out[0], col_out[1], b, "Base Color")
    return m.mat


def metal(name="Metal", color=(0.75, 0.55, 0.3), roughness=0.3, tarnish=0.35):
    m = NB(name)
    b = m.bsdf(Metallic=1.0)
    nz = m.noise(scale=40, detail=8, loc=(-600, 0))
    c = m.ramp(nz, "Fac", [(0.3, tuple(x * (1 - tarnish) for x in color)), (0.7, color)])
    m.link(c, "Color", b, "Base Color")
    r = m.ramp(nz, "Fac", [(0.3, (roughness * 1.6,) * 3), (0.7, (roughness * 0.6,) * 3)], loc=(-300, -250))
    m.link(r, "Color", b, "Roughness")
    return m.mat


def wood(name="Wood", color=(0.18, 0.09, 0.04)):
    m = NB(name)
    b = m.bsdf(Roughness=0.45, **{"Coat Weight": 0.25, "Coat Roughness": 0.25})
    tc = m.n("ShaderNodeTexCoord", (-1000, 0))
    mp = m.n("ShaderNodeMapping", (-800, 0))
    mp.inputs["Scale"].default_value = (1.0, 12.0, 1.0)
    m.link(tc, "Object", mp, "Vector")
    nz = m.n("ShaderNodeTexNoise", (-600, 0), Scale=6.0, Detail=10.0, Distortion=4.0)
    m.link(mp, "Vector", nz, "Vector")
    r = m.ramp(nz, "Fac", [(0.35, tuple(c * 0.45 for c in color)), (0.55, color), (0.7, tuple(c * 1.4 for c in color))])
    m.link(r, "Color", b, "Base Color")
    bump = m.bump(nz, "Fac", strength=0.15, distance=0.002)
    m.link(bump, "Normal", b, "Normal")
    return m.mat


def wax(name="Wax"):
    m = NB(name)
    b = m.bsdf(Roughness=0.35, **{"Subsurface Weight": 0.9, "Subsurface Scale": 0.03, "Base Color": (0.9, 0.82, 0.62, 1)})
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.8, 0.5)
    return m.mat


def flame(name="Flame", strength=40.0):
    """Mum alevi: tabandan uca sıcaklık gradyanı, saydam kenar."""
    m = NB(name)
    tc = m.n("ShaderNodeTexCoord", (-900, 0))
    sep = m.n("ShaderNodeSeparateXYZ", (-700, 0))
    m.link(tc, "Generated", sep, "Vector")
    r = m.ramp(sep, "Z", [(0.0, (0.15, 0.25, 1.0)), (0.15, (1.0, 0.55, 0.12)), (0.6, (1.0, 0.82, 0.45)), (1.0, (1.0, 0.35, 0.05))], loc=(-450, 0))
    em = m.n("ShaderNodeEmission", (0, 100), Strength=strength)
    m.link(r, "Color", em, "Color")
    tr = m.n("ShaderNodeBsdfTransparent", (0, -100))
    lw = m.n("ShaderNodeLayerWeight", (-450, -250), Blend=0.35)
    mix = m.n("ShaderNodeMixShader", (400, 0))
    inv = m.n("ShaderNodeMath", (-200, -250), operation="POWER")
    inv.inputs[1].default_value = 1.5
    m.link(lw, "Facing", inv, 0)
    m.link(inv, "Value", mix, "Fac")
    m.link(em, 0, mix, 1)
    m.link(tr, 0, mix, 2)
    m.link(mix, 0, m.out, "Surface")
    return m.mat


def image_material(name, image, roughness=0.6, bump_strength=0.08):
    m = NB(name)
    b = m.bsdf(Roughness=roughness)
    tex = m.n("ShaderNodeTexImage", (-500, 0))
    tex.image = image
    m.link(tex, "Color", b, "Base Color")
    bw = m.n("ShaderNodeRGBToBW", (-200, -250))
    m.link(tex, "Color", bw, "Color")
    bump = m.bump(bw, "Val", strength=bump_strength, distance=0.001)
    m.link(bump, "Normal", b, "Normal")
    return m.mat


def volume(name="Haze", density=0.02, color=(1.0, 0.92, 0.82), anisotropy=0.3):
    m = NB(name)
    v = m.n("ShaderNodeVolumePrincipled", (500, 0), Density=density, Anisotropy=anisotropy)
    v.inputs["Color"].default_value = (*color, 1)
    m.link(v, 0, m.out, "Volume")
    return m.mat


def emissive(name, color, strength):
    m = NB(name)
    e = m.n("ShaderNodeEmission", (500, 0), Strength=strength)
    e.inputs["Color"].default_value = (*color, 1)
    m.link(e, 0, m.out, "Surface")
    return m.mat
