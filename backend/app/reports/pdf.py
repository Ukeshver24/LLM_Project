"""Render a report dict to PDF with ReportLab (DejaVu Sans font bundled with Matplotlib)."""

from __future__ import annotations

import html
import re
from pathlib import Path

import matplotlib
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

_FONT_DIR = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
if "DejaVu" not in pdfmetrics.getRegisteredFontNames():
    pdfmetrics.registerFont(TTFont("DejaVu", str(_FONT_DIR / "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(_FONT_DIR / "DejaVuSans-Bold.ttf")))
    pdfmetrics.registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold")

INK, INK2, ACCENT, RULE = colors.HexColor("#191919"), colors.HexColor("#666666"), \
    colors.HexColor("#1b64be"), colors.HexColor("#d9d9d9")
BODY = ParagraphStyle("body", fontName="DejaVu", fontSize=9, leading=13, textColor=INK)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=7.5, leading=10, textColor=INK2)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8, leading=10.5)
H1 = ParagraphStyle("h1", parent=BODY, fontName="DejaVu-Bold", fontSize=17, leading=21, textColor=ACCENT)
H2 = ParagraphStyle("h2", parent=BODY, fontName="DejaVu-Bold", fontSize=11.5, leading=15,
                    spaceBefore=10, spaceAfter=4)
BULLET = ParagraphStyle("bullet", parent=BODY, leftIndent=10, bulletIndent=2)


def _inline(text: str) -> str:
    """Escape text and turn **bold** into <b>…</b> for ReportLab paragraphs."""
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", html.escape(str(text)))


def _fmt(value, unit: str = "") -> str:
    if value is None or value == "":
        return "—"
    if isinstance(value, float):
        value = f"{value:.4g}"
    return f"{value} {unit}".strip()


def _table(rows: list[list], widths: list[float], header: bool = True) -> Table:
    data = [[Paragraph(_inline(c), CELL) for c in row] for row in rows]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1 if header else 0)
    style = [("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
             ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f2f5fa")),
                  ("FONTNAME", (0, 0), (-1, 0), "DejaVu-Bold")]
    t.setStyle(TableStyle(style))
    return t


def _narrative(text: str) -> list:
    flow = []
    for block in re.split(r"\n\s*\n", text):
        for line in block.splitlines():
            line = line.strip()
            if not line:
                continue
            if re.match(r"^[-*•]\s+", line):
                flow.append(Paragraph(_inline(re.sub(r"^[-*•]\s+", "", line)), BULLET, bulletText="•"))
            else:
                flow.append(Paragraph(_inline(line), BODY))
        flow.append(Spacer(1, 4))
    return flow


def _footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("DejaVu", 7)
    canvas.setFillColor(INK2)
    canvas.drawString(18 * mm, 10 * mm, "ASTROMIND – LLM · Findings are preliminary and require expert validation.")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def render_pdf(report: dict, figures: dict[str, Path], path: Path) -> Path:
    r = report
    story: list = [
        Paragraph("ASTROMIND – LLM · Astronomical Insight Report", H1),
        Paragraph(_inline(f"Target: {r['target']}" + (f" · Planet: {r['planet']}" if r["planet"] else "")
                          + f" · Generated {r['created_at'][:16].replace('T', ' ')} UTC"), SMALL),
        Spacer(1, 6),
    ]
    for w in r["warnings"]:
        story.append(Paragraph(_inline(f"Note: {w}"), SMALL))

    story.append(Paragraph("Summary metrics", H2))
    rows = [["Metric", "Value", "How it is computed"]]
    rows += [[m["label"], _fmt(m["value"], m["unit"]), m["method"]] for m in r["metrics"]]
    story.append(_table(rows, [38, 40, 96]))

    if r["narrative"]:
        story.append(Paragraph("AI-generated narrative (preliminary)", H2))
        story += _narrative(r["narrative"]["text"])
        story.append(Paragraph(_inline(
            f"Written by {r['narrative']['model']} using only the catalogue data [Data] and the numbered "
            "literature passages listed under References. Verify important statements in the sources."), SMALL))

    if "light_curve" in figures:
        lc = r["light_curve"]
        m = lc["measurement"]
        story.append(KeepTogether([  # keep the heading on the same page as its figure
            Paragraph("Transit light curve", H2),
            Image(str(figures["light_curve"]), width=174 * mm, height=72.5 * mm),
            Paragraph(_inline(
                f"{r['planet']} folded on P = {lc['ephemeris']['period_days']:.4f} d (KOI catalogue) using "
                f"{lc['points']:,} Kepler measurements from {len(lc['segments'])} quarter(s). "
                f"{m['transits_covered']} transit(s) covered; measured depth "
                f"{_fmt(m.get('depth_ppm'))} ± {_fmt(m.get('depth_err_ppm'))} ppm versus catalogue "
                f"{_fmt(m.get('catalogue_depth_ppm'))} ppm."), SMALL),
        ]))

    if "spectrum" in figures:
        sp = r["spectrum"]
        story.append(KeepTogether([
            Paragraph("Stellar spectrum", H2),
            Image(str(figures["spectrum"]), width=174 * mm, height=72.5 * mm),
        ]))
        rows = [["Line", "Observed at (Å)", "Depth"]] + [
            [line["name"], f"{line['wavelength']:.1f}", _fmt(line["depth_percent"], "%")] for line in sp["lines"]]
        story.append(_table(rows, [40, 40, 30]))
        story.append(Paragraph(_inline(
            f"LAMOST pipeline class {sp['meta'].get('Pipeline class', '—')}; radial velocity "
            f"{_fmt(sp['radial_velocity_kms'], 'km/s')}; wavelengths in {sp['wavelength_frame']}; line "
            "positions shifted by the radial velocity."), SMALL))
    else:
        story.append(Paragraph("Stellar spectrum", H2))
        story.append(Paragraph(_inline(f"No public spectrum is available for {r['target']}."), BODY))

    if r["star"]:
        s = r["star"]
        story.append(Paragraph("Host star parameters", H2))
        rows = [["Parameter", "Value"],
                ["Object ID (aliases)", f"{s['object_id']} ({', '.join(s['aliases']) or '—'})"],
                ["RA / Dec (J2000)", f"{s['ra_hms'] or '—'} / {s['dec_dms'] or '—'}"],
                ["Apparent magnitude", f"{_fmt(s['magnitude'])} ({s['magnitude_band'] or '—'} band)"],
                ["Spectral type", _fmt(s["spectral_type"])],
                ["Effective temperature", _fmt(s["teff_k"], "K")],
                ["Status / notes", f"{s['status']}. " + " ".join(s["notes"])]]
        story.append(_table(rows, [45, 129]))

    if r["planets"]:
        story.append(Paragraph("Planets", H2))
        rows = [["Planet", "Period (d)", "Radius (R⊕)", "a (AU)", "Insolation (S⊕)", "Teq (K)", "Status"]]
        rows += [[p["name"], _fmt(p.get("period_days")), _fmt(p.get("radius_earth")),
                  _fmt(p.get("semi_major_axis_au")), _fmt(p.get("insolation_earth")),
                  _fmt(p.get("equilibrium_temp_k")), _fmt(p.get("disposition"))] for p in r["planets"]]
        story.append(_table(rows, [32, 22, 22, 20, 28, 20, 30]))

    if r["catalogue"]:
        story.append(Paragraph("Star catalogue", H2))
        rows = [["Star", "Spectral type", "Teff (K)", "Magnitude", "Status"]]
        rows += [[s["object_id"], _fmt(s["spectral_type"]), _fmt(s["teff_k"]),
                  f"{_fmt(s['magnitude'])} ({s['magnitude_band'] or '—'})", s["status"]] for s in r["catalogue"]]
        story.append(_table(rows, [40, 32, 28, 40, 34]))

    story.append(Paragraph("References", H2))
    for ref in r["references"]:
        doi = f" doi:{ref['doi']}" if ref.get("doi") else ""
        story.append(Paragraph(_inline(f"[{ref['number']}] {ref['citation']}, “{ref['title']}”, "
                                       f"{ref.get('venue', '')} ({ref.get('year', '')}), p. {ref['page']}.{doi}"), SMALL))
    if not r["references"]:
        story.append(Paragraph("No literature passages were cited.", SMALL))
    story.append(Spacer(1, 4))
    story.append(Paragraph("Data sources and acknowledgements", ParagraphStyle("h3", parent=SMALL, fontName="DejaVu-Bold")))
    for src in r["data_sources"]:
        story.append(Paragraph(_inline(src), SMALL))

    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=18 * mm,
                            title=f"AstroMind report: {r['target']}", author="ASTROMIND – LLM")
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return path
