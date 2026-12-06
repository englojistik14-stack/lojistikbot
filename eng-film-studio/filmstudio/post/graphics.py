"""Typography & motion-graphics frames (end card, draft cards, thumbnail) rendered with Pillow."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT_CANDIDATES = {
    "bold": ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/arialbd.ttf",
             "/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/Library/Fonts/Arial Bold.ttf",
             "/usr/share/fonts/opentype/inter/Inter-Bold.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
    "regular": ["C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf",
                "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf",
                "/usr/share/fonts/opentype/inter/Inter-Regular.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
}


def font_path(weight: str = "bold") -> str | None:
    for p in FONT_CANDIDATES[weight]:
        if Path(p).exists():
            return p
    return None


def font(size: int, weight: str = "bold") -> ImageFont.FreeTypeFont:
    p = font_path(weight)
    return ImageFont.truetype(p, size) if p else ImageFont.load_default()


def _hex(c: str) -> tuple:
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def _wrap(draw, text, fnt, max_w):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def endcard_frames(out_dir: Path, size: tuple[int, int], lines: list[str], website: str, tagline: str,
                   palette: dict, logo: str | None = None) -> dict:
    """Returns {'bg': png, 'fg': png(with alpha)} so the editor can fade the text in over the background."""
    w, h = size
    out_dir.mkdir(parents=True, exist_ok=True)
    prim, acc = _hex(palette.get("primary", "#0B1F3A")), _hex(palette.get("accent", "#F2A900"))
    bg = Image.new("RGB", size, prim)
    # subtle radial light
    glow = Image.new("L", size, 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse([w * 0.15, h * 0.1, w * 0.85, h * 0.9], fill=70)
    glow = glow.filter(ImageFilter.GaussianBlur(min(w, h) // 4))
    bg = Image.composite(Image.new("RGB", size, tuple(min(255, c + 40) for c in prim)), bg, glow)
    fg = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(fg)
    scale = min(w, h) / 1080
    y = h * (0.30 if w >= h else 0.36)
    if logo and Path(logo).exists():
        lg = Image.open(logo).convert("RGBA")
        maxw, maxh = int(w * 0.45), int(h * 0.18)
        lg.thumbnail((maxw, maxh), Image.LANCZOS)
        fg.alpha_composite(lg, (int((w - lg.width) / 2), int(y)))
        y += lg.height + 40 * scale
        rest = lines[1:] if lines else []
    else:
        rest = lines[1:] if lines else []
        title = lines[0] if lines else ""
        f1 = font(int(110 * scale))
        tw = d.textlength(title, font=f1)
        if tw > w * 0.86:
            f1 = font(int(110 * scale * w * 0.86 / tw))
            tw = d.textlength(title, font=f1)
        d.text(((w - tw) / 2, y), title, font=f1, fill=(255, 255, 255, 255))
        y += f1.size * 1.25
    # accent rule
    d.rectangle([w / 2 - 60 * scale, y, w / 2 + 60 * scale, y + 6 * scale], fill=acc + (255,))
    y += 40 * scale
    f2 = font(int(44 * scale), "regular")
    for ln in rest:
        for sub in _wrap(d, ln, f2, w * 0.85):
            tw = d.textlength(sub, font=f2)
            d.text(((w - tw) / 2, y), sub, font=f2, fill=(232, 236, 241, 255))
            y += f2.size * 1.35
    if website:
        y += 20 * scale
        f3 = font(int(46 * scale))
        tw = d.textlength(website, font=f3)
        d.text(((w - tw) / 2, y), website, font=f3, fill=acc + (255,))
    bgp, fgp = out_dir / f"endcard_bg_{w}x{h}.png", out_dir / f"endcard_fg_{w}x{h}.png"
    bg.save(bgp)
    fg.save(fgp)
    return {"bg": bgp, "fg": fgp}


def draft_card(path: Path, scene: dict) -> None:
    w, h = 1920, 1080
    img = Image.new("RGB", (w, h), (24, 26, 30))
    d = ImageDraw.Draw(img)
    for x in range(0, w, 120):
        d.line([(x, 0), (x, h)], fill=(32, 35, 40))
    for y in range(0, h, 120):
        d.line([(0, y), (w, y)], fill=(32, 35, 40))
    d.rectangle([0, 0, w, 90], fill=(180, 30, 30))
    d.text((40, 18), "DRAFT - NO FOOTAGE SOURCE AVAILABLE - NOT FOR PUBLICATION", font=font(46), fill="white")
    d.text((80, 170), f"SCENE {scene['n']:02d} · {scene['id'].upper()} · {scene['duration']}s", font=font(64), fill=(242, 169, 0))
    y = 290
    for ln in _wrap(d, "Planned shot: " + scene["image_prompt"][:420], font(36, "regular"), w - 160)[:9]:
        d.text((80, y), ln, font=font(36, "regular"), fill=(220, 220, 220))
        y += 50
    d.text((80, h - 150), "Add a free Pexels/Pixabay key, run ComfyUI locally, or put your own footage in library/footage",
           font=font(32, "regular"), fill=(150, 150, 150))
    img.save(path)


def thumbnail(frame: Path, out: Path, headline: str, brand: str, palette: dict) -> None:
    img = Image.open(frame).convert("RGB").resize((1920, 1080), Image.LANCZOS)
    grad = Image.new("L", (1, 1080))
    for y in range(1080):
        grad.putpixel((0, y), int(max(0, (y - 380) / 700) * 230))
    shade = Image.new("RGB", img.size, (0, 0, 0))
    img = Image.composite(shade, img, grad.resize(img.size))
    d = ImageDraw.Draw(img)
    f = font(96)
    y = 1080 - 120
    lines = _wrap(d, headline, f, 1700)
    y -= len(lines) * 110 + 70
    for ln in lines:
        d.text((90, y), ln, font=f, fill="white")
        y += 110
    acc = _hex(palette.get("accent", "#F2A900"))
    d.rectangle([90, y + 18, 230, y + 28], fill=acc)
    d.text((250, y + 2), brand.upper(), font=font(44), fill=acc)
    img.save(out, quality=92)

