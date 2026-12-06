"""storyboard.pdf - one row per shot with a frame from the chosen footage."""
from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from . import graphics


def _register_font() -> str:
    for weight, name in (("regular", "FSRegular"),):
        p = graphics.font_path(weight)
        if p and p.lower().endswith(".ttf"):
            try:
                pdfmetrics.registerFont(TTFont(name, p))
                return name
            except Exception:  # noqa: BLE001
                pass
        for cand in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf",
                     "/System/Library/Fonts/Supplemental/Arial.ttf"):
            if Path(cand).exists():
                pdfmetrics.registerFont(TTFont(name, cand))
                return name
    return "Helvetica"


def build_storyboard_pdf(project, out: Path) -> None:
    fname = _register_font()
    ss = getSampleStyleSheet()
    for s in ss.byName.values():
        s.fontName = fname
    small = ss["BodyText"].clone("small", fontSize=8, leading=10, fontName=fname)
    story_json = project.read_json("storyboard")
    footage = {r["n"]: r for r in (project.read_json("footage") or {}).get("scenes", [])}
    tl = {x["n"]: x for x in (project.read_json("timeline") or {}).get("scenes", [])}
    script = project.read_json("script")
    doc = SimpleDocTemplate(str(out), pagesize=landscape(A4), leftMargin=12 * mm, rightMargin=12 * mm,
                            topMargin=10 * mm, bottomMargin=10 * mm, title=f"Storyboard {project.id}")
    elems = [Paragraph(f"{script['title']} - Storyboard", ss["Title"]),
             Paragraph(f"Project {project.id} · {len(story_json['shots'])} shots + end card", ss["Normal"]),
             Spacer(1, 4 * mm)]
    rows = [["#", "Frame", "Shot / camera / light", "Voice-over", "Source / QC"]]
    for sh in story_json["shots"]:
        r = footage.get(sh["n"])
        img = ""
        if r and r["qc"]["metrics"].get("frames"):
            fp = Path(r["qc"]["metrics"]["frames"][len(r["qc"]["metrics"]["frames"]) // 2])
            if fp.exists():
                img = Image(str(fp), width=60 * mm, height=33.75 * mm)
        t = tl.get(sh["n"], {})
        rows.append([
            str(sh["n"]), img,
            Paragraph(f"<b>{sh['id']}</b> · {t.get('duration', sh['duration'])}s<br/>{sh['shot']} · {sh['lens']}<br/>"
                      f"{sh['lighting']}<br/>→ {sh['transition_out']}", small),
            Paragraph(sh["voiceover"], small),
            Paragraph((f"{r['asset']['source_type']}<br/>{r['asset']['provider']}<br/>QC {r['qc']['total']}/100"
                       if r else "-"), small)])
    ec = script["endcard"]
    rows.append(["END", "", Paragraph(f"End card · {ec['duration']}s", small),
                 Paragraph("<br/>".join(ec["lines"] + [ec.get("website", "")]), small), ""])
    t = Table(rows, colWidths=[10 * mm, 63 * mm, 70 * mm, 80 * mm, 45 * mm], repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0B1F3A")),
                           ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("FONTNAME", (0, 0), (-1, -1), fname), ("FONTSIZE", (0, 0), (-1, -1), 8),
                           ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CCCCCC"))]))
    elems.append(t)
    doc.build(elems)
