"""Accuracy report generation: annotated image and PDF.

The annotated image is drawn with Pillow (Unicode-capable TrueType font) and
the PDF is assembled with ReportLab's platypus layout.
"""

import io
import logging
from datetime import datetime
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image as RLImage
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

logger = logging.getLogger(__name__)

PASS_COLOR = (5, 150, 105)
FAIL_COLOR = (220, 38, 38)
UNLINKED_COLOR = (2, 132, 199)
TEXT_COLOR = (17, 24, 39)
MUTED_COLOR = (75, 85, 99)

_FONT_CANDIDATES = (
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
)

_PDF_FONT: str | None = None


def _font_path() -> str | None:
    for candidate in _FONT_CANDIDATES:
        if Path(candidate).is_file():
            return candidate
    return None


def _pil_font(size: int):
    path = _font_path()
    if path:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            pass
    return ImageFont.load_default()


def _pdf_font() -> str:
    global _PDF_FONT
    if _PDF_FONT is not None:
        return _PDF_FONT
    path = _font_path()
    if path:
        try:
            pdfmetrics.registerFont(TTFont("DrawCheckSans", path))
            _PDF_FONT = "DrawCheckSans"
            return _PDF_FONT
        except Exception:  # noqa: BLE001 - fall back to a built-in font
            logger.warning("Could not register TrueType font, using Helvetica")
    _PDF_FONT = "Helvetica"
    return _PDF_FONT


# --------------------------------------------------------------------------- #
# Annotated image
# --------------------------------------------------------------------------- #
def annotate_image(
    image_bytes: bytes,
    items: list[dict],
    measurements: list[dict],
    title: str,
    summary: dict,
) -> bytes:
    """Draw measurement lines, labels and PASS/FAIL colours on the rectified image."""
    image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    width, height = image.size

    header_h = max(96, int(height * 0.075))
    canvas = Image.new("RGB", (width, height + header_h), (255, 255, 255))
    canvas.paste(image, (0, header_h))
    draw = ImageDraw.Draw(canvas)

    title_font = _pil_font(max(22, width // 42))
    sub_font = _pil_font(max(16, width // 64))
    label_font = _pil_font(max(18, width // 56))

    draw.text((24, 14), title, fill=TEXT_COLOR, font=title_font)
    pass_rate = summary.get("pass_rate")
    overall = summary.get("overall_accuracy")
    summary_text = (
        f"Passed {summary['passed']}  ·  Failed {summary['failed']}  ·  "
        f"Unmeasured {summary['unmeasured']}  ·  Pass rate "
        f"{pass_rate if pass_rate is not None else '—'}%  ·  Overall accuracy "
        f"{overall if overall is not None else '—'}%"
    )
    title_size = getattr(title_font, "size", 24)
    draw.text((24, 14 + title_size + 10), summary_text, fill=MUTED_COLOR, font=sub_font)
    draw.line([(0, header_h - 1), (width, header_h - 1)], fill=(229, 231, 235), width=2)

    by_id = {measurement["id"]: measurement for measurement in measurements}
    linked_ids = {
        item["measurement_id"]
        for item in items
        if item.get("measurement_id") is not None and item["measurement_id"] in by_id
    }

    def _draw_measurement(points: list[list[float]], color, label: str, kind: str) -> None:
        pts = [(float(p[0]), float(p[1]) + header_h) for p in points]
        if kind == "angle" and len(pts) == 3:
            draw.line(pts, fill=color, width=4)
        else:
            draw.line(pts[:2], fill=color, width=4)

        radius = 7
        for x, y in pts:
            draw.ellipse(
                [x - radius, y - radius, x + radius, y + radius],
                fill=color,
                outline=(255, 255, 255),
                width=2,
            )

        if kind == "angle" and len(pts) == 3:
            lx, ly = pts[1]
        else:
            lx = (pts[0][0] + pts[1][0]) / 2
            ly = (pts[0][1] + pts[1][1]) / 2

        bbox = draw.textbbox((0, 0), label, font=label_font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]
        pad = 6
        x0 = lx - text_w / 2 - pad
        y0 = ly - text_h - 2 * pad - 8
        draw.rounded_rectangle(
            [x0, y0, x0 + text_w + 2 * pad, y0 + text_h + 2 * pad],
            radius=6,
            fill=(255, 255, 255),
            outline=color,
            width=2,
        )
        draw.text((x0 + pad, y0 + pad - bbox[1]), label, fill=color, font=label_font)

    # Linked measurements, coloured by PASS / FAIL.
    for item in items:
        measurement_id = item.get("measurement_id")
        if measurement_id is None or measurement_id not in by_id:
            continue
        measurement = by_id[measurement_id]
        color = PASS_COLOR if item["status"] == "pass" else FAIL_COLOR
        unit = "°" if measurement["kind"] == "angle" else " mm"
        verdict = "PASS" if item["status"] == "pass" else "FAIL"
        label = f"{item['label']}: {measurement['value_mm']:.2f}{unit}  {verdict}"
        _draw_measurement(measurement["points"], color, label, measurement["kind"])

    # Unlinked measurements in blue.
    for measurement in measurements:
        if measurement["id"] in linked_ids:
            continue
        unit = "°" if measurement["kind"] == "angle" else " mm"
        label = f"{measurement.get('label') or 'Measurement'}: {measurement['value_mm']:.2f}{unit}"
        _draw_measurement(measurement["points"], UNLINKED_COLOR, label, measurement["kind"])

    out = io.BytesIO()
    canvas.save(out, format="PNG", optimize=True)
    return out.getvalue()


# --------------------------------------------------------------------------- #
# PDF
# --------------------------------------------------------------------------- #
def _tolerance(item: dict) -> str:
    plus, minus = item["tol_plus"], item["tol_minus"]
    if plus == 0 and minus == 0:
        return "—"
    if plus == minus:
        return f"±{plus:g}"
    return f"+{plus:g} / −{minus:g}"


def _signed(value: float, unit: str) -> str:
    rounded = round(value, 2)
    if rounded > 0:
        return f"+{rounded:g} {unit}"
    if rounded < 0:
        return f"−{abs(rounded):g} {unit}"
    return f"0 {unit}"


def _rl_image(data: bytes, max_width: float, max_height: float) -> RLImage | None:
    try:
        with Image.open(io.BytesIO(data)) as img:
            width, height = img.size
        scale = min(max_width / width, max_height / height, 1.0)
        return RLImage(io.BytesIO(data), width=width * scale, height=height * scale)
    except Exception:  # noqa: BLE001
        logger.warning("Could not embed image in PDF")
        return None


def build_pdf(
    *,
    title: str,
    drawing_name: str,
    capture_name: str,
    generated_at: datetime,
    summary: dict,
    items: list[dict],
    calibration: dict | None,
    annotated_png: bytes,
) -> bytes:
    font = _pdf_font()
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=title,
        author="DrawCheck",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DCTitle",
        parent=styles["Title"],
        fontName=font,
        fontSize=20,
        leading=24,
        alignment=0,
        textColor=colors.HexColor("#111827"),
    )
    sub_style = ParagraphStyle(
        "DCSub",
        parent=styles["Normal"],
        fontName=font,
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#4b5563"),
    )
    h2 = ParagraphStyle(
        "DCH2",
        parent=styles["Heading2"],
        fontName=font,
        fontSize=12.5,
        leading=16,
        spaceBefore=12,
        spaceAfter=6,
        textColor=colors.HexColor("#111827"),
    )
    cell = ParagraphStyle(
        "DCCell",
        parent=styles["Normal"],
        fontName=font,
        fontSize=8.5,
        leading=11,
    )

    story: list = []
    story.append(Paragraph("DrawCheck — Accuracy Report", title_style))
    story.append(Paragraph(f"<b>{escape(title)}</b>", sub_style))
    story.append(
        Paragraph(
            f"Drawing: {escape(drawing_name)} &nbsp;·&nbsp; Capture: {escape(capture_name)} "
            f"&nbsp;·&nbsp; Generated: {generated_at.strftime('%Y-%m-%d %H:%M UTC')}",
            sub_style,
        )
    )
    story.append(Spacer(1, 10))

    # --- Summary tiles ------------------------------------------------------
    summary_rows = [
        ["Passed", "Failed", "Unmeasured", "Pass rate", "Overall accuracy", "Max deviation"],
        [
            str(summary["passed"]),
            str(summary["failed"]),
            str(summary["unmeasured"]),
            f"{summary['pass_rate']}%" if summary["pass_rate"] is not None else "—",
            f"{summary['overall_accuracy']}%" if summary["overall_accuracy"] is not None else "—",
            (
                f"{summary['max_abs_deviation']} mm"
                if summary["max_abs_deviation"] is not None
                else "—"
            ),
        ],
    ]
    summary_table = Table(summary_rows, colWidths=[29 * mm] * 6)
    summary_style = [
        ("FONTNAME", (0, 0), (-1, -1), font),
        ("FONTSIZE", (0, 0), (-1, 0), 8),
        ("FONTSIZE", (0, 1), (-1, 1), 13),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#6b7280")),
        ("TEXTCOLOR", (0, 1), (0, 1), colors.HexColor("#059669")),
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f9fafb")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
    ]
    if summary["failed"]:
        summary_style.append(("TEXTCOLOR", (1, 1), (1, 1), colors.HexColor("#dc2626")))
    summary_table.setStyle(TableStyle(summary_style))
    story.append(summary_table)

    # --- Annotated image ----------------------------------------------------
    story.append(Paragraph("Annotated capture", h2))
    annotated = _rl_image(annotated_png, max_width=174 * mm, max_height=135 * mm)
    if annotated is not None:
        story.append(annotated)

    # --- Results table ------------------------------------------------------
    story.append(Paragraph("Dimension results", h2))
    rows: list[list] = [
        ["Dimension", "Nominal", "Tolerance", "Measured", "Deviation", "Accuracy", "Status"]
    ]
    for item in items:
        rows.append(
            [
                Paragraph(escape(item["label"]), cell),
                f"{item['nominal']:g} {item['unit']}",
                _tolerance(item),
                f"{item['measured']:.2f} {item['unit']}" if item["measured"] is not None else "—",
                _signed(item["deviation"], item["unit"]) if item["deviation"] is not None else "—",
                f"{item['accuracy_pct']:.2f}%" if item["accuracy_pct"] is not None else "—",
                item["status"].upper() if item["status"] != "unmeasured" else "—",
            ]
        )

    results_table = Table(
        rows,
        colWidths=[46 * mm, 20 * mm, 24 * mm, 24 * mm, 24 * mm, 18 * mm, 18 * mm],
        repeatRows=1,
    )
    results_style = [
        ("FONTNAME", (0, 0), (-1, -1), font),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#111827")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#e5e7eb")),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    for index, item in enumerate(items, start=1):
        if item["status"] == "pass":
            results_style.append(("TEXTCOLOR", (6, index), (6, index), colors.HexColor("#059669")))
        elif item["status"] == "fail":
            results_style.append(("TEXTCOLOR", (6, index), (6, index), colors.HexColor("#dc2626")))
        else:
            results_style.append(("TEXTCOLOR", (6, index), (6, index), colors.HexColor("#9ca3af")))
    results_table.setStyle(TableStyle(results_style))
    story.append(results_table)

    # --- Calibration --------------------------------------------------------
    if calibration:
        story.append(Paragraph("Calibration", h2))
        cal_rows = [
            [
                "Rectified scale",
                f"{calibration['px_per_mm']} px/mm",
                "Photo scale",
                f"{calibration['source_px_per_mm']} px/mm",
            ],
            [
                "Marker size",
                f"{calibration['marker_size_mm']} mm",
                "Markers detected",
                str(calibration["markers_detected"]),
            ],
            [
                "Quality score",
                f"{calibration['quality_score']} / 100",
                "Sharpness",
                str(calibration["sharpness"]),
            ],
        ]
        cal_table = Table(cal_rows, colWidths=[34 * mm, 53 * mm, 34 * mm, 53 * mm])
        cal_table.setStyle(
            TableStyle(
                [
                    ("FONTNAME", (0, 0), (-1, -1), font),
                    ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                    ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#6b7280")),
                    ("TEXTCOLOR", (2, 0), (2, -1), colors.HexColor("#6b7280")),
                    ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f9fafb")),
                    ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
                    ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
                    ("TOPPADDING", (0, 0), (-1, -1), 4),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(cal_table)

        warnings = calibration.get("warnings") or []
        if warnings:
            story.append(Spacer(1, 4))
            for warning in warnings:
                story.append(Paragraph(f"⚠ {escape(str(warning))}", sub_style))

    story.append(Spacer(1, 14))
    story.append(
        Paragraph(
            "Generated by DrawCheck — Automated Drawing-Based Project Measurement and "
            "Accuracy Verification System.",
            sub_style,
        )
    )

    doc.build(story)
    return buffer.getvalue()
