"""Production-grade Vedic Kundli PDF report generator using ReportLab."""

from __future__ import annotations

import io
import re
from datetime import datetime
from typing import Any, Optional
from xml.sax.saxutils import escape as xml_escape

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as pdf_canvas
from reportlab.platypus import (
    HRFlowable,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from llm_service import _detect_key_yogas


# ---------------------------------------------------------------------------
# Brand Palette (matches Jyotish Studio warm parchment & saffron theme)
# ---------------------------------------------------------------------------
C_BG_IVORY = colors.HexColor("#FBF6EE")
C_SURFACE = colors.HexColor("#FFFDF9")
C_MUTED_BG = colors.HexColor("#F4ECE0")
C_INK = colors.HexColor("#231B16")
C_INK_MUTED = colors.HexColor("#68584C")
C_SAFFRON = colors.HexColor("#BC4622")
C_SAFFRON_DARK = colors.HexColor("#923417")
C_SAFFRON_SOFT = colors.HexColor("#F9E8E1")
C_GOLD = colors.HexColor("#A97B2E")
C_GOLD_SOFT = colors.HexColor("#F7EFE0")
C_BORDER = colors.HexColor("#DFD1BE")
C_BORDER_STRONG = colors.HexColor("#C7B194")
C_GREEN = colors.HexColor("#2C6E49")
C_GREEN_BG = colors.HexColor("#E6F2EB")
C_AMBER = colors.HexColor("#A36312")
C_AMBER_BG = colors.HexColor("#FBF1DF")
C_WHITE = colors.white

PAGE_W, PAGE_H = A4
MARGIN_X = 14 * mm
CONTENT_W = PAGE_W - 2 * MARGIN_X

PLANET_SHORT: dict[str, str] = {
    "Ascendant": "Asc",
    "Sun": "Su",
    "Moon": "Mo",
    "Mars": "Ma",
    "Mercury": "Me",
    "Jupiter": "Ju",
    "Venus": "Ve",
    "Saturn": "Sa",
    "Rahu": "Ra",
    "Ketu": "Ke",
}

# Exact North Indian SVG coordinate layout (0..400, flipped vertically into ReportLab)
HOUSE_LAYOUT: list[tuple[int, tuple[float, float], tuple[float, float]]] = [
    (1, (200, 174), (200, 96)),
    (2, (100, 82), (100, 38)),
    (3, (82, 105), (38, 104)),
    (4, (172, 205), (92, 202)),
    (5, (82, 305), (38, 304)),
    (6, (100, 328), (100, 366)),
    (7, (200, 236), (200, 308)),
    (8, (300, 328), (300, 366)),
    (9, (318, 305), (362, 304)),
    (10, (228, 205), (308, 202)),
    (11, (318, 105), (362, 104)),
    (12, (300, 82), (300, 38)),
]

PREDICTION_SECTIONS = [
    "Health",
    "Emotion",
    "Luck",
    "Profession",
    "Personal Life",
    "Travel",
]


def _fmt_date(iso: str) -> str:
    if iso and len(iso) == 10 and iso.count("-") == 2:
        y, m, d = iso.split("-")
        return f"{d}/{m}/{y}"
    return iso or "—"


def _safe(value: Any) -> str:
    return xml_escape(str(value if value is not None and value != "" else "—"))


def _safe_markdown(value: str) -> str:
    escaped = xml_escape(value or "")
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    return escaped.replace("\n", "<br/>")


def _safe_filename(name: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9_-]+", "_", (name or "Native").strip()).strip("_")
    return f"{clean or 'Native'}_Kundli_Report.pdf"


# ---------------------------------------------------------------------------
# Page Chrome (subtle Vedic border frame + running header/footer + Page X of Y)
# ---------------------------------------------------------------------------
def _draw_page_background(canvas: pdf_canvas.Canvas, doc: SimpleDocTemplate, report_name: str):
    """Paint warm ivory background, double Vedic hairline border, and header/footer behind flowables."""
    canvas.saveState()

    # Soft ivory page backdrop (drawn BEFORE flowables so nothing gets covered!)
    canvas.setFillColor(C_BG_IVORY)
    canvas.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)

    # Refined outer & inner hairline Vedic frame
    canvas.setStrokeColor(C_BORDER_STRONG)
    canvas.setLineWidth(0.9)
    canvas.rect(7 * mm, 7 * mm, PAGE_W - 14 * mm, PAGE_H - 14 * mm, stroke=1, fill=0)

    canvas.setStrokeColor(C_BORDER)
    canvas.setLineWidth(0.45)
    canvas.rect(8.6 * mm, 8.6 * mm, PAGE_W - 17.2 * mm, PAGE_H - 17.2 * mm, stroke=1, fill=0)

    # Running header on interior pages
    if doc.page > 1:
        canvas.setFont("Helvetica-Bold", 7.2)
        canvas.setFillColor(C_SAFFRON)
        canvas.drawString(MARGIN_X, PAGE_H - 13.5 * mm, "JYOTISH STUDIO  ·  VEDIC KUNDLI PATRIKA")
        canvas.setFont("Helvetica", 7.2)
        canvas.setFillColor(C_INK_MUTED)
        canvas.drawRightString(PAGE_W - MARGIN_X, PAGE_H - 13.5 * mm, report_name)
        canvas.setStrokeColor(C_BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN_X, PAGE_H - 15 * mm, PAGE_W - MARGIN_X, PAGE_H - 15 * mm)

    # Footer line and left text (Page X of Y is stamped by NumberedPatrikaCanvas)
    canvas.setStrokeColor(C_BORDER)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN_X, 14.5 * mm, PAGE_W - MARGIN_X, 14.5 * mm)

    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(C_INK_MUTED)
    canvas.drawString(
        MARGIN_X,
        11.2 * mm,
        "Calculated with Swiss Ephemeris (Lahiri Ayanamsa)  ·  For cultural reflection & guidance",
    )

    canvas.restoreState()


class NumberedPatrikaCanvas(pdf_canvas.Canvas):
    """Canvas stamping Page X of Y footer after total page count is known."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states: list[dict[str, Any]] = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.saveState()
            self.setFont("Helvetica-Bold", 7.2)
            self.setFillColor(C_GOLD)
            self.drawRightString(PAGE_W - MARGIN_X, 11.2 * mm, f"Page {self._pageNumber} of {total}")
            self.restoreState()
            super().showPage()
        super().save()


# ---------------------------------------------------------------------------
# Vector North Indian Diamond Chart
# ---------------------------------------------------------------------------
def _build_north_indian_chart(
    kundli_data: dict[str, Any],
    mode: str = "lagna",
    size_pt: float = 216.0,
) -> Drawing:
    pad = 6.0
    total = size_pt + 2 * pad
    d = Drawing(total, total)
    scale = size_pt / 400.0

    def pt(x: float, y: float) -> tuple[float, float]:
        return pad + x * scale, pad + (400.0 - y) * scale

    # Warm chart surface
    d.add(Rect(pad, pad, size_pt, size_pt, fillColor=C_SURFACE, strokeColor=C_SAFFRON_DARK, strokeWidth=1.5))

    # Tint House 1 (top central kite = Lagna / Chandra) softly
    kite = [pt(200, 0), pt(300, 100), pt(200, 200), pt(100, 100)]
    d.add(
        Polygon(
            [c for pair in kite for c in pair],
            fillColor=C_SAFFRON_SOFT,
            strokeColor=C_GOLD,
            strokeWidth=0.6,
        )
    )

    # Diagonals
    for (x1, y1), (x2, y2) in [((0, 0), (400, 400)), ((400, 0), (0, 400))]:
        px1, py1 = pt(x1, y1)
        px2, py2 = pt(x2, y2)
        d.add(Line(px1, py1, px2, py2, strokeColor=C_BORDER_STRONG, strokeWidth=0.9))

    # Inner diamond
    diamond = [(200, 0), (400, 200), (200, 400), (0, 200)]
    for i in range(4):
        px1, py1 = pt(*diamond[i])
        px2, py2 = pt(*diamond[(i + 1) % 4])
        d.add(Line(px1, py1, px2, py2, strokeColor=C_GOLD, strokeWidth=1.0))

    # Outer border redraw on top
    d.add(Rect(pad, pad, size_pt, size_pt, fillColor=None, strokeColor=C_SAFFRON_DARK, strokeWidth=1.4))

    ref_idx = (
        int(kundli_data["planets"]["Moon"]["rashi_index"])
        if mode == "moon"
        else int(kundli_data["ascendant"]["rashi_index"])
    )

    house_map: dict[int, list[tuple[str, bool]]] = {h: [] for h in range(1, 13)}
    asc_rashi = int(kundli_data["ascendant"]["rashi_index"])
    asc_house = ((asc_rashi - ref_idx + 12) % 12) + 1
    house_map[asc_house].append(("Asc", False))

    for pname, pdata in kundli_data.get("planets", {}).items():
        p_rashi = int(pdata["rashi_index"])
        h = ((p_rashi - ref_idx + 12) % 12) + 1
        house_map[h].append((PLANET_SHORT.get(pname, pname[:2]), bool(pdata.get("retrograde"))))

    for house, num_xy, ctr_xy in HOUSE_LAYOUT:
        rashi_num = ((ref_idx - 1 + (house - 1)) % 12) + 1
        nx, ny = pt(*num_xy)
        d.add(
            String(
                nx,
                ny - 2.6,
                str(rashi_num),
                fontName="Helvetica-Bold",
                fontSize=7.4,
                fillColor=C_GOLD,
                textAnchor="middle",
            )
        )

        occ = house_map[house]
        if occ:
            rows: list[list[tuple[str, bool]]] = [occ[i : i + 2] for i in range(0, len(occ), 2)]
            lh = 9.8
            cx, cy = pt(*ctr_xy)
            start_y = cy + ((len(rows) - 1) * lh) / 2.0 - 2.6
            for r_i, row in enumerate(rows):
                label = "  ".join(f"{abbr}{'*' if retro else ''}" for abbr, retro in row)
                color = C_SAFFRON_DARK if (house == 1 and r_i == 0 and row[0][0] == "Asc") else C_INK
                d.add(
                    String(
                        cx,
                        start_y - r_i * lh,
                        label,
                        fontName="Helvetica-Bold",
                        fontSize=7.8,
                        fillColor=color,
                        textAnchor="middle",
                    )
                )

    return d


# ---------------------------------------------------------------------------
# Helpers for Styles & Prediction Parsing
# ---------------------------------------------------------------------------
def _make_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "eyebrow": ParagraphStyle(
            "eyebrow",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.5,
            leading=10,
            textColor=C_GOLD_SOFT,
            alignment=TA_CENTER,
            letterSpacing=1.2,
        ),
        "cover_name": ParagraphStyle(
            "cover_name",
            parent=base["Title"],
            fontName="Times-Bold",
            fontSize=24,
            leading=28,
            textColor=C_WHITE,
            alignment=TA_CENTER,
            spaceAfter=2,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=13,
            textColor=colors.HexColor("#F7DFD6"),
            alignment=TA_CENTER,
        ),
        "section_h": ParagraphStyle(
            "section_h",
            parent=base["Heading2"],
            fontName="Times-Bold",
            fontSize=13.5,
            leading=17,
            textColor=C_SAFFRON_DARK,
            spaceBefore=6,
            spaceAfter=4,
        ),
        "card_label": ParagraphStyle(
            "card_label",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=6.8,
            leading=9,
            textColor=C_INK_MUTED,
        ),
        "card_val": ParagraphStyle(
            "card_val",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=9.2,
            leading=12,
            textColor=C_INK,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=8.3,
            leading=12,
            textColor=C_INK,
        ),
        "body_muted": ParagraphStyle(
            "body_muted",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.8,
            leading=10.8,
            textColor=C_INK_MUTED,
        ),
        "body_center": ParagraphStyle(
            "body_center",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.6,
            leading=11,
            textColor=C_INK,
            alignment=TA_CENTER,
        ),
        "th": ParagraphStyle(
            "th",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.3,
            leading=9.5,
            textColor=C_WHITE,
        ),
        "td": ParagraphStyle(
            "td",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=7.8,
            leading=10,
            textColor=C_INK,
        ),
        "td_b": ParagraphStyle(
            "td_b",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=7.8,
            leading=10,
            textColor=C_INK,
        ),
        "pred_title": ParagraphStyle(
            "pred_title",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=8.8,
            leading=11,
            textColor=C_SAFFRON_DARK,
            spaceAfter=2,
        ),
    }


def _parse_predictions(raw_text: str) -> Optional[dict[str, str]]:
    if not raw_text:
        return None
    pattern = re.compile(
        r"\*\*\s*(Health|Emotion|Luck|Profession|Personal Life|Travel)\s*:?\s*\*\*\s*:?\s*",
        re.IGNORECASE,
    )
    matches = list(pattern.finditer(raw_text))
    if len(matches) < 2:
        return None

    out: dict[str, str] = {}
    for i, m in enumerate(matches):
        key_lower = m.group(1).lower()
        canonical = next((s for s in PREDICTION_SECTIONS if s.lower() == key_lower), m.group(1))
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(raw_text)
        chunk = raw_text[start:end].strip()
        if i == len(matches) - 1:
            chunk = re.sub(r"\n\s*Note:.*$", "", chunk, flags=re.IGNORECASE | re.DOTALL).strip()
        out[canonical] = chunk
    return out


def _default_prediction_cards(data: dict[str, Any]) -> dict[str, str]:
    dasha_planet = data.get("dasha", {}).get("current", {}).get("mahadasha", {}).get("planet", "current")
    return {
        "Health": f"Lagna {data['summary']['lagna']} benefits from consistent sleep, hydration, and light daily movement.",
        "Emotion": f"Chandra Rashi {data['summary']['chandra_rashi']} ({data['summary']['janma_nakshatra']}) brings inner strength and intuitive focus.",
        "Luck": f"Active {dasha_planet} Mahadasha and natal yogas favour patient preparation and timely decisions.",
        "Profession": "Focus on steady skill-building, clear communication, and long-term goals aligned with your 10th house.",
        "Personal Life": "Warm dialogue and mutual respect bring stability across family and close relationships.",
        "Travel": "Plan short or long journeys thoughtfully for smoother timing and productive outcomes.",
    }


def _section_heading(text: str, styles: dict[str, ParagraphStyle]) -> list[Any]:
    return [
        Paragraph(_safe(text), styles["section_h"]),
        HRFlowable(width="100%", thickness=0.9, color=C_GOLD, spaceBefore=0, spaceAfter=6),
    ]


def _kv_table(
    rows: list[tuple[str, Any]],
    col_widths: tuple[float, float],
    styles: dict[str, ParagraphStyle],
    header: Optional[str] = None,
) -> Table:
    data: list[list[Any]] = []
    if header:
        data.append([Paragraph(_safe(header), styles["th"]), ""])
    for k, v in rows:
        data.append([Paragraph(_safe(k), styles["td_b"]), Paragraph(_safe(v), styles["td"])])

    t = Table(data, colWidths=list(col_widths), repeatRows=1 if header else 0)
    ts = [
        ("BACKGROUND", (0, 0), (-1, -1), C_SURFACE),
        ("GRID", (0, 0), (-1, -1), 0.45, C_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5.5),
        ("TOPPADDING", (0, 0), (-1, -1), 2.7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.7),
    ]
    start_row = 0
    if header:
        ts += [
            ("SPAN", (0, 0), (1, 0)),
            ("BACKGROUND", (0, 0), (1, 0), C_SAFFRON_DARK),
            ("TOPPADDING", (0, 0), (1, 0), 4),
            ("BOTTOMPADDING", (0, 0), (1, 0), 4),
        ]
        start_row = 1
    for r in range(start_row, len(data)):
        if (r - start_row) % 2 == 1:
            ts.append(("BACKGROUND", (0, r), (-1, r), C_MUTED_BG))
    t.setStyle(TableStyle(ts))
    return t


# ---------------------------------------------------------------------------
# Main PDF Builder
# ---------------------------------------------------------------------------
def build_kundli_pdf(
    kundli_data: dict[str, Any],
    prediction_text: str = "",
) -> tuple[bytes, str]:
    """Build a polished multi-page Vedic Kundli PDF report and return (pdf_bytes, filename)."""
    name = kundli_data.get("name") or "Native"
    filename = _safe_filename(name)
    bd = kundli_data.get("birth_details", {})
    loc = kundli_data.get("location", {})
    summary = kundli_data.get("summary", {})
    panchang = kundli_data.get("panchang", {})
    num = kundli_data.get("numerology", {})
    doshas = kundli_data.get("doshas", {})
    dasha = kundli_data.get("dasha", {})
    remedies = kundli_data.get("remedies", {})

    buf = io.BytesIO()
    styles = _make_styles()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=MARGIN_X,
        rightMargin=MARGIN_X,
        topMargin=17 * mm,
        bottomMargin=18 * mm,
        title=f"{name} - Vedic Kundli Report",
        author="Jyotish Studio",
        subject="Lahiri Ayanamsa Janam Kundli Patrika",
    )

    story: list[Any] = []

    # =====================================================================
    # PAGE 1: Cover Banner + Core Summary + Dual Vector Charts + Key Yogas
    # =====================================================================
    dob_str = _fmt_date(bd.get("dob", ""))
    time_str = str(bd.get("time", ""))[:5]
    place_str = f"{loc.get('city', '')}, {loc.get('country', '')}".strip(", ")
    gender_str = kundli_data.get("gender") or ""
    subtitle_parts = [f"{dob_str}  |  {time_str}", place_str]
    if gender_str:
        subtitle_parts.append(gender_str)
    subtitle_parts.append(f"Lahiri {kundli_data.get('ayanamsa', {}).get('value_degrees', 0):.4f}°")

    banner = Table(
        [
            [Paragraph("JYOTISH STUDIO  ·  VEDIC JANAM KUNDLI PATRIKA", styles["eyebrow"])],
            [Paragraph(_safe(name), styles["cover_name"])],
            [Paragraph(_safe("   •   ".join(p for p in subtitle_parts if p)), styles["cover_sub"])],
        ],
        colWidths=[CONTENT_W],
    )
    banner.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), C_SAFFRON),
                ("LINEBELOW", (0, -1), (-1, -1), 3, C_GOLD),
                ("TOPPADDING", (0, 0), (-1, 0), 14),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 14),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
            ]
        )
    )
    story.append(banner)
    story.append(Spacer(1, 10))

    # 4-card core summary strip
    strip_w = CONTENT_W / 4.0
    strip_cells = [
        [
            Paragraph("ASCENDANT (LAGNA)", styles["card_label"]),
            Paragraph("CHANDRA RASHI (MOON)", styles["card_label"]),
            Paragraph("JANMA NAKSHATRA", styles["card_label"]),
            Paragraph("SURYA RASHI (SUN)", styles["card_label"]),
        ],
        [
            Paragraph(_safe(summary.get("lagna")), styles["card_val"]),
            Paragraph(_safe(summary.get("chandra_rashi")), styles["card_val"]),
            Paragraph(_safe(summary.get("janma_nakshatra")), styles["card_val"]),
            Paragraph(_safe(summary.get("surya_rashi")), styles["card_val"]),
        ],
    ]
    strip_tbl = Table(strip_cells, colWidths=[strip_w] * 4)
    strip_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), C_SURFACE),
                ("GRID", (0, 0), (-1, -1), 0.6, C_BORDER_STRONG),
                ("LINEABOVE", (0, 0), (-1, 0), 2, C_GOLD),
                ("TOPPADDING", (0, 0), (-1, 0), 6),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 2),
                ("TOPPADDING", (0, 1), (-1, 1), 1),
                ("BOTTOMPADDING", (0, 1), (-1, 1), 7),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("LINEBELOW", (0, 0), (-1, 0), 0, C_SURFACE),
            ]
        )
    )
    story.append(strip_tbl)
    story.append(Spacer(1, 12))

    # Dual vector North Indian Diamond charts: Lagna (D1) & Chandra (Moon)
    story.extend(_section_heading("North Indian Birth Charts (D1 Lagna & Chandra)", styles))
    lagna_drawing = _build_north_indian_chart(kundli_data, mode="lagna", size_pt=216)
    moon_drawing = _build_north_indian_chart(kundli_data, mode="moon", size_pt=216)

    chart_row = Table(
        [
            [
                Paragraph("Lagna Chart (D1)", styles["body_center"]),
                Paragraph("Chandra (Moon) Chart", styles["body_center"]),
            ],
            [lagna_drawing, moon_drawing],
            [
                Paragraph("Top diamond = House 1 (Lagna) · * = Retrograde", styles["body_muted"]),
                Paragraph("Top diamond = Moon Sign · Anti-clockwise houses", styles["body_muted"]),
            ],
        ],
        colWidths=[CONTENT_W / 2.0, CONTENT_W / 2.0],
    )
    chart_row.setStyle(
        TableStyle(
            [
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(chart_row)
    story.append(Spacer(1, 10))

    # Key Yogas & Chart Highlights box
    yogas = _detect_key_yogas(kundli_data)
    story.extend(_section_heading("Key Vedic Yogas & Chart Highlights", styles))
    if yogas:
        yoga_rows = [[Paragraph(f"<b>•</b>  {_safe(y)}", styles["body"])] for y in yogas]
    else:
        yoga_rows = [[Paragraph("Balanced planetary distribution across key houses.", styles["body"])]]
    yoga_box = Table(yoga_rows, colWidths=[CONTENT_W])
    yoga_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), C_GOLD_SOFT),
                ("BOX", (0, 0), (-1, -1), 0.7, C_GOLD),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
            ]
        )
    )
    story.append(yoga_box)
    story.append(Spacer(1, 10))

    # Quick Current Dasha Snapshot on Cover Page
    cur_d = dasha.get("current", {})
    if cur_d:
        md_c = cur_d.get("mahadasha", {})
        ad_c = cur_d.get("antardasha", {})
        pd_c = cur_d.get("pratyantardasha", {})
        snap_tbl = Table(
            [
                [
                    Paragraph("CURRENT MAHADASHA", styles["card_label"]),
                    Paragraph("CURRENT ANTARDASHA", styles["card_label"]),
                    Paragraph("CURRENT PRATYANTARDASHA", styles["card_label"]),
                ],
                [
                    Paragraph(f"<b>{_safe(md_c.get('planet'))}</b><br/><font size='7' color='#68584C'>{_safe(md_c.get('start'))} to {_safe(md_c.get('end'))}</font>", styles["body"]),
                    Paragraph(f"<b>{_safe(ad_c.get('planet'))}</b><br/><font size='7' color='#68584C'>{_safe(ad_c.get('start'))} to {_safe(ad_c.get('end'))}</font>", styles["body"]),
                    Paragraph(f"<b>{_safe(pd_c.get('planet'))}</b><br/><font size='7' color='#68584C'>{_safe(pd_c.get('start'))} to {_safe(pd_c.get('end'))}</font>", styles["body"]),
                ],
            ],
            colWidths=[CONTENT_W / 3.0] * 3,
        )
        snap_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (0, -1), C_SAFFRON_SOFT),
                    ("BACKGROUND", (1, 0), (-1, -1), C_SURFACE),
                    ("GRID", (0, 0), (-1, -1), 0.55, C_BORDER_STRONG),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (-1, 0), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
                    ("TOPPADDING", (0, 1), (-1, 1), 2),
                    ("BOTTOMPADDING", (0, 1), (-1, 1), 6),
                    ("LINEBELOW", (0, 0), (-1, 0), 0, C_SURFACE),
                ]
            )
        )
        story.append(snap_tbl)

    story.append(Spacer(1, 8))
    gen_note = datetime.now().strftime("%d %b %Y")
    story.append(
        Paragraph(
            f"Generated by Jyotish Studio  ·  {gen_note}  ·  Coordinates: {loc.get('latitude', '')}°N, {loc.get('longitude', '')}°E ({loc.get('timezone', '')})",
            styles["body_muted"],
        )
    )

    # =====================================================================
    # PAGE 2: Basic Details, Numerology, Panchang & Full Planetary Positions
    # =====================================================================
    story.append(PageBreak())
    story.extend(_section_heading("Basic Birth Details & Numerology", styles))

    basic_rows = [
        ("Full Name", name),
        ("Birth Date & Time", f"{dob_str} | {time_str}"),
        ("Birth Place", place_str),
        ("Gender", gender_str or "Not specified"),
        ("Coordinates", f"{loc.get('latitude', '—')}, {loc.get('longitude', '—')}"),
        ("Timezone", loc.get("timezone", "—")),
        ("Ascendant (Lagna)", summary.get("lagna")),
        ("Moon Sign (Rashi)", summary.get("chandra_rashi")),
        ("Sun Sign", summary.get("surya_rashi")),
        ("Nakshatra / Charan", f"{panchang.get('nakshatra', '—')} (Pada {panchang.get('charan', '—')})"),
    ]
    num_rows = [
        ("Radical No. (Moolank)", num.get("radical_number")),
        ("Destiny No. (Bhagyank)", num.get("destiny_number")),
        ("Name Number", num.get("name_number")),
        ("Radical Ruler", num.get("radical_ruler")),
        ("Friendly / Neutral / Evil", f"{num.get('friendly_number', '—')}  |  {num.get('neutral_number', '—')}  |  {num.get('evil_number', '—')}"),
        ("Lucky Day", num.get("lucky_day")),
        ("Lucky Color", num.get("lucky_color")),
        ("Lucky God", num.get("lucky_god")),
        ("Lucky Stone", f"{num.get('lucky_stone', '—')} ({num.get('lucky_substone', '—')})"),
        ("Lucky Metal / Mantra", f"{num.get('lucky_metal', '—')}  ·  {num.get('lucky_mantra', '—')}"),
    ]

    half_gap = 6
    half_w = (CONTENT_W - half_gap) / 2.0
    dual_basic = Table(
        [
            [
                _kv_table(basic_rows, (half_w * 0.42, half_w * 0.58), styles, header="Birth Profile"),
                "",
                _kv_table(num_rows, (half_w * 0.42, half_w * 0.58), styles, header="Favourable & Numerology"),
            ]
        ],
        colWidths=[half_w, half_gap, half_w],
    )
    dual_basic.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    story.append(dual_basic)
    story.append(Spacer(1, 7))

    # Avkahada / Panchang 3-column grid
    story.extend(_section_heading("Avkahada & Panchang Chakra", styles))
    p_items = [
        ("Tithi", panchang.get("tithi")),
        ("Yog", panchang.get("yog")),
        ("Karan", panchang.get("karan")),
        ("Nakshatra Lord", panchang.get("nakshatra_lord")),
        ("Sign Lord", panchang.get("sign_lord")),
        ("Name Alphabet", panchang.get("name_alphabet")),
        ("Tatva", panchang.get("tatva")),
        ("Paya", panchang.get("paya")),
        ("Varna", panchang.get("varna")),
        ("Gan", panchang.get("gan")),
        ("Nadi", panchang.get("nadi")),
        ("Yoni", panchang.get("yoni")),
        ("Vashya", panchang.get("vashya")),
        ("Yunja", panchang.get("yunja")),
        ("Charan (Pada)", panchang.get("charan")),
    ]
    p_grid_rows: list[list[Any]] = []
    for i in range(0, len(p_items), 3):
        row_cells = []
        for k, v in p_items[i : i + 3]:
            row_cells.append(
                Paragraph(
                    f"<font size='6.5' color='#68584C'><b>{_safe(k.upper())}</b></font><br/>"
                    f"<font size='8.4' color='#231B16'><b>{_safe(v)}</b></font>",
                    styles["body"],
                )
            )
        p_grid_rows.append(row_cells)
    p_tbl = Table(p_grid_rows, colWidths=[CONTENT_W / 3.0] * 3)
    p_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), C_SURFACE),
                ("GRID", (0, 0), (-1, -1), 0.45, C_BORDER),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 3.3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3.3),
            ]
        )
    )
    story.append(p_tbl)
    story.append(Spacer(1, 8))

    # Full Planetary Positions Table
    story.extend(_section_heading("Position of Planets (Sidereal · Lahiri Ayanamsa)", styles))
    p_col_w = [
        CONTENT_W * 0.17,
        CONTENT_W * 0.05,
        CONTENT_W * 0.15,
        CONTENT_W * 0.11,
        CONTENT_W * 0.14,
        CONTENT_W * 0.19,
        CONTENT_W * 0.11,
        CONTENT_W * 0.08,
    ]
    planet_rows: list[list[Any]] = [
        [
            Paragraph(h, styles["th"])
            for h in ["Planet", "R", "Sign", "Sign Lord", "Degree", "Nakshatra (Pada)", "Nak. Lord", "House"]
        ]
    ]

    def append_planet(label: str, pd: dict[str, Any], muted: bool = False):
        name_st = styles["td"] if muted else styles["td_b"]
        retro_txt = "R" if pd.get("retrograde") else "-"
        planet_rows.append(
            [
                Paragraph(_safe(label), name_st),
                Paragraph(
                    f"<font color='#BC4622'><b>{retro_txt}</b></font>" if retro_txt == "R" else "-",
                    styles["td"],
                ),
                Paragraph(_safe(pd.get("rashi")), styles["td"]),
                Paragraph(_safe(pd.get("rashi_lord")), styles["td"]),
                Paragraph(_safe(pd.get("degree_dms")), styles["td"]),
                Paragraph(_safe(f"{pd.get('nakshatra', '')} (P{pd.get('pada', '')})"), styles["td"]),
                Paragraph(_safe(pd.get("nakshatra_lord")), styles["td"]),
                Paragraph(_safe(pd.get("house")), styles["td_b"]),
            ]
        )

    for pname, pdata in kundli_data.get("planets", {}).items():
        append_planet(f"{pname} ({pdata.get('vedic_name', '')})", pdata)
    append_planet("Ascendant (Lagna)", kundli_data["ascendant"])
    outer_start_row = len(planet_rows)
    for pname, pdata in kundli_data.get("outer_planets", {}).items():
        append_planet(f"{pname} (Outer)", pdata, muted=True)

    pt_tbl = Table(planet_rows, colWidths=p_col_w, repeatRows=1)
    pt_style = [
        ("BACKGROUND", (0, 0), (-1, 0), C_SAFFRON_DARK),
        ("BACKGROUND", (0, 1), (-1, -1), C_SURFACE),
        ("GRID", (0, 0), (-1, -1), 0.45, C_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3.1),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.1),
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ("ALIGN", (7, 0), (7, -1), "CENTER"),
    ]
    for r in range(1, len(planet_rows)):
        if r >= outer_start_row:
            pt_style.append(("BACKGROUND", (0, r), (-1, r), C_GOLD_SOFT))
        elif r % 2 == 0:
            pt_style.append(("BACKGROUND", (0, r), (-1, r), C_MUTED_BG))
    pt_tbl.setStyle(TableStyle(pt_style))
    story.append(pt_tbl)

    # =====================================================================
    # PAGE 3: Dosha Analysis & Vimshottari Dasha Timeline
    # =====================================================================
    story.append(PageBreak())
    story.extend(_section_heading("Dosha Analysis", styles))

    def dosha_card(d: dict[str, Any]) -> Table:
        level = d.get("level", "none")
        badge_bg, badge_fg = (
            (C_GREEN_BG, C_GREEN)
            if level == "none"
            else (C_AMBER_BG, C_AMBER)
            if level == "mild"
            else (C_SAFFRON_SOFT, C_SAFFRON_DARK)
        )
        lines = [f"<font size='8' color='#231B16'>{_safe(d.get('summary'))}</font>"]
        if d.get("type"):
            lines.append(f"<font size='7.4' color='#68584C'><b>Type:</b> {_safe(d['type'])} Kaal Sarp</font>")
        for c in d.get("cancellations", []):
            lines.append(f"<font size='7.2' color='#68584C'>• {_safe(c)}</font>")
        if d.get("note"):
            lines.append(f"<font size='7.1' color='#68584C'><i>{_safe(d['note'])}</i></font>")

        card = Table(
            [
                [
                    Paragraph(f"<b>{_safe(d.get('title'))}</b>", styles["td_b"]),
                    Paragraph(
                        f"<b><font color='{badge_fg.hexval()}'>{_safe(d.get('status'))}</font></b>",
                        ParagraphStyle("badge", parent=styles["td"], alignment=TA_CENTER, fontSize=7),
                    ),
                ],
                [Paragraph("<br/>".join(lines), styles["body"]), ""],
            ],
            colWidths=[half_w * 0.64, half_w * 0.36],
        )
        card.setStyle(
            TableStyle(
                [
                    ("SPAN", (0, 1), (1, 1)),
                    ("BACKGROUND", (0, 0), (-1, -1), C_SURFACE),
                    ("BACKGROUND", (1, 0), (1, 0), badge_bg),
                    ("BOX", (0, 0), (-1, -1), 0.65, C_BORDER_STRONG),
                    ("LINEBELOW", (0, 0), (-1, 0), 0.45, C_BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        return card

    d_list = [doshas.get(k) for k in ("manglik", "kalsarpa", "sadhesati", "pitra") if doshas.get(k)]
    dosha_grid_rows = []
    for i in range(0, len(d_list), 2):
        left_c = dosha_card(d_list[i])
        right_c = dosha_card(d_list[i + 1]) if i + 1 < len(d_list) else ""
        dosha_grid_rows.append([left_c, "", right_c])
    d_tbl = Table(dosha_grid_rows, colWidths=[half_w, half_gap, half_w])
    d_tbl.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    story.append(d_tbl)
    story.append(Spacer(1, 10))

    # Vimshottari Mahadasha Timeline
    story.extend(_section_heading("Vimshottari Mahadasha Timeline", styles))
    md_rows: list[list[Any]] = [
        [Paragraph(h, styles["th"]) for h in ["Planet", "Start Date", "End Date", "Duration", "Status"]]
    ]
    current_md_obj = None
    for md in dasha.get("mahadashas", []):
        is_cur = bool(md.get("is_current"))
        if is_cur:
            current_md_obj = md
        md_rows.append(
            [
                Paragraph(f"<b>{_safe(md.get('abbr'))}</b>  ·  {_safe(md.get('planet'))}", styles["td_b" if is_cur else "td"]),
                Paragraph(_safe(md.get("start")), styles["td"]),
                Paragraph(_safe(md.get("end")), styles["td"]),
                Paragraph(f"{md.get('years', '')} yrs", styles["td"]),
                Paragraph(
                    "<b><font color='#BC4622'>ACTIVE</font></b>" if is_cur else "—",
                    styles["td"],
                ),
            ]
        )

    md_tbl = Table(
        md_rows,
        colWidths=[CONTENT_W * 0.25, CONTENT_W * 0.25, CONTENT_W * 0.25, CONTENT_W * 0.13, CONTENT_W * 0.12],
        repeatRows=1,
    )
    md_style = [
        ("BACKGROUND", (0, 0), (-1, 0), C_SAFFRON_DARK),
        ("BACKGROUND", (0, 1), (-1, -1), C_SURFACE),
        ("GRID", (0, 0), (-1, -1), 0.45, C_BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ("ALIGN", (4, 0), (4, -1), "CENTER"),
    ]
    for idx, md in enumerate(dasha.get("mahadashas", []), start=1):
        if md.get("is_current"):
            md_style.append(("BACKGROUND", (0, idx), (-1, idx), C_SAFFRON_SOFT))
        elif idx % 2 == 0:
            md_style.append(("BACKGROUND", (0, idx), (-1, idx), C_MUTED_BG))
    md_tbl.setStyle(TableStyle(md_style))
    story.append(md_tbl)
    story.append(Spacer(1, 10))

    # Active Mahadasha Antardasha Breakdown
    if current_md_obj and current_md_obj.get("antardashas"):
        story.extend(_section_heading(f"Antardashas inside Current {current_md_obj['planet']} Mahadasha", styles))
        ads = current_md_obj["antardashas"]
        ad_cells = []
        for i in range(0, len(ads), 3):
            row_c = []
            for j in range(3):
                if i + j < len(ads):
                    ad = ads[i + j]
                    tag = " <font color='#BC4622'><b>(NOW)</b></font>" if ad.get("is_current") else ""
                    row_c.append(
                        Paragraph(
                            f"<b>{_safe(current_md_obj['abbr'])}–{_safe(ad['abbr'])}</b> ({_safe(ad['planet'])}){tag}<br/>"
                            f"<font size='7' color='#68584C'>{_safe(ad['start'].split(' ')[0])} → {_safe(ad['end'].split(' ')[0])}</font>",
                            styles["body"],
                        )
                    )
                else:
                    row_c.append("")
            ad_cells.append(row_c)
        ad_tbl = Table(ad_cells, colWidths=[CONTENT_W / 3.0] * 3)
        ad_st = [
            ("BACKGROUND", (0, 0), (-1, -1), C_SURFACE),
            ("GRID", (0, 0), (-1, -1), 0.45, C_BORDER),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]
        for r_idx in range(len(ad_cells)):
            for c_idx in range(3):
                pos = r_idx * 3 + c_idx
                if pos < len(ads) and ads[pos].get("is_current"):
                    ad_st.append(("BACKGROUND", (c_idx, r_idx), (c_idx, r_idx), C_SAFFRON_SOFT))
        ad_tbl.setStyle(TableStyle(ad_st))
        story.append(ad_tbl)

    # =====================================================================
    # PAGE 4: Expert Predictions + Practical Remedies & Disclaimer
    # =====================================================================
    story.append(PageBreak())
    parsed_preds = _parse_predictions(prediction_text)
    pred_source_label = "AI Hinglish Reading · Local Ollama" if prediction_text.strip() else "Chart Summary Guidance"
    story.extend(_section_heading(f"Predictions & Guidance — {pred_source_label}", styles))

    if parsed_preds:
        pred_items = [(k, parsed_preds[k]) for k in PREDICTION_SECTIONS if parsed_preds.get(k)]
        p_cards = []
        for i in range(0, len(pred_items), 2):
            row = []
            for j in range(2):
                if i + j < len(pred_items):
                    title, text = pred_items[i + j]
                    cell = Table(
                        [
                            [Paragraph(_safe(title), styles["pred_title"])],
                            [Paragraph(_safe_markdown(text), styles["body"])],
                        ],
                        colWidths=[half_w],
                    )
                    cell.setStyle(
                        TableStyle(
                            [
                                ("BACKGROUND", (0, 0), (-1, -1), C_SURFACE),
                                ("BOX", (0, 0), (-1, -1), 0.6, C_BORDER_STRONG),
                                ("LINEABOVE", (0, 0), (-1, 0), 2, C_SAFFRON),
                                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                                ("TOPPADDING", (0, 0), (-1, 0), 6),
                                ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
                                ("TOPPADDING", (0, 1), (-1, 1), 1),
                                ("BOTTOMPADDING", (0, 1), (-1, 1), 7),
                            ]
                        )
                    )
                    row.append(cell)
                else:
                    row.append("")
            p_cards.append([row[0], "", row[1]])
        pg = Table(p_cards, colWidths=[half_w, half_gap, half_w])
        pg.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        story.append(pg)
    elif prediction_text.strip():
        story.append(
            Table(
                [[Paragraph(_safe_markdown(prediction_text.strip()), styles["body"])]],
                colWidths=[CONTENT_W],
                style=TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, -1), C_SURFACE),
                        ("BOX", (0, 0), (-1, -1), 0.6, C_BORDER_STRONG),
                        ("LEFTPADDING", (0, 0), (-1, -1), 10),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                        ("TOPPADDING", (0, 0), (-1, -1), 8),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                    ]
                ),
            )
        )
    else:
        defaults = _default_prediction_cards(kundli_data)
        p_cards = []
        items = list(defaults.items())
        for i in range(0, len(items), 2):
            row = []
            for j in range(2):
                title, text = items[i + j]
                cell = Table(
                    [
                        [Paragraph(_safe(title), styles["pred_title"])],
                        [Paragraph(_safe(text), styles["body"])],
                    ],
                    colWidths=[half_w],
                )
                cell.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, -1), C_SURFACE),
                            ("BOX", (0, 0), (-1, -1), 0.6, C_BORDER_STRONG),
                            ("LINEABOVE", (0, 0), (-1, 0), 2, C_GOLD),
                            ("LEFTPADDING", (0, 0), (-1, -1), 8),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                            ("TOPPADDING", (0, 0), (-1, 0), 6),
                            ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
                            ("TOPPADDING", (0, 1), (-1, 1), 1),
                            ("BOTTOMPADDING", (0, 1), (-1, 1), 7),
                        ]
                    )
                )
                row.append(cell)
            p_cards.append([row[0], "", row[1]])
        pg = Table(p_cards, colWidths=[half_w, half_gap, half_w])
        pg.setStyle(
            TableStyle(
                [
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 0),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                    ("TOPPADDING", (0, 0), (-1, -1), 0),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                ]
            )
        )
        story.append(pg)

    story.append(Spacer(1, 10))

    # Friendly Gemstones Table
    story.extend(_section_heading("Remedies — Gemstones, Rudraksha & Daily Practice", styles))
    gems = remedies.get("gemstones", [])
    if gems:
        gem_rows = [[Paragraph(h, styles["th"]) for h in ["Role", "Planet", "Gemstone", "Substone", "Metal / Finger", "Day"]]]
        for g in gems:
            gem_rows.append(
                [
                    Paragraph(_safe(g.get("role")), styles["td_b"]),
                    Paragraph(_safe(g.get("planet")), styles["td"]),
                    Paragraph(_safe(g.get("gem")), styles["td_b"]),
                    Paragraph(_safe(g.get("substone")), styles["td"]),
                    Paragraph(_safe(f"{g.get('metal', '')} · {g.get('finger', '')}"), styles["td"]),
                    Paragraph(_safe(g.get("day")), styles["td"]),
                ]
            )
        g_tbl = Table(
            gem_rows,
            colWidths=[CONTENT_W * 0.22, CONTENT_W * 0.10, CONTENT_W * 0.21, CONTENT_W * 0.15, CONTENT_W * 0.21, CONTENT_W * 0.11],
            repeatRows=1,
        )
        g_style = [
            ("BACKGROUND", (0, 0), (-1, 0), C_SAFFRON_DARK),
            ("BACKGROUND", (0, 1), (-1, -1), C_SURFACE),
            ("GRID", (0, 0), (-1, -1), 0.45, C_BORDER),
            ("LEFTPADDING", (0, 0), (-1, -1), 6),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 4.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
        ]
        for r in range(1, len(gem_rows)):
            if r % 2 == 0:
                g_style.append(("BACKGROUND", (0, r), (-1, r), C_MUTED_BG))
        g_tbl.setStyle(TableStyle(g_style))
        story.append(g_tbl)
        story.append(Spacer(1, 8))

    # Rudraksha & Sadhesati tips side-by-side
    rud_rows = [(r.get("mukhi", "") + " Rudraksha", r.get("purpose", "")) for r in remedies.get("rudraksha", [])]
    ss_tips = remedies.get("sadhesati", {}).get("tips", [])
    ss_rows = [[Paragraph(f"<b>•</b>  {_safe(t)}", styles["body"])] for t in ss_tips]
    ss_box = Table(
        [[Paragraph("Sadhesati / Shani Practical Remedies", styles["th"])]] + ss_rows,
        colWidths=[half_w],
    )
    ss_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), C_GOLD),
                ("BACKGROUND", (0, 1), (-1, -1), C_SURFACE),
                ("BOX", (0, 0), (-1, -1), 0.55, C_BORDER_STRONG),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 4.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4.5),
            ]
        )
    )
    rem_pair = Table(
        [[_kv_table(rud_rows, (half_w * 0.34, half_w * 0.66), styles, header="Recommended Rudraksha"), "", ss_box]],
        colWidths=[half_w, half_gap, half_w],
    )
    rem_pair.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                ("TOPPADDING", (0, 0), (-1, -1), 0),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )
    story.append(rem_pair)
    story.append(Spacer(1, 10))

    # Disclaimer box
    disclaimer = (
        f"<b>Note:</b> {_safe(remedies.get('general_note', ''))} "
        "This Kundli Patrika is prepared using Swiss Ephemeris sidereal calculations (Lahiri Ayanamsa) "
        "for traditional astrological insight and self-reflection, not deterministic guarantees."
    )
    disc_tbl = Table([[Paragraph(disclaimer, styles["body_muted"])]], colWidths=[CONTENT_W])
    disc_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), C_GOLD_SOFT),
                ("BOX", (0, 0), (-1, -1), 0.5, C_GOLD),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(disc_tbl)

    report_label = f"{name}  ·  {dob_str}"
    bg_cb = lambda c, d: _draw_page_background(c, d, report_label)
    doc.build(
        story,
        onFirstPage=bg_cb,
        onLaterPages=bg_cb,
        canvasmaker=NumberedPatrikaCanvas,
    )
    return buf.getvalue(), filename
