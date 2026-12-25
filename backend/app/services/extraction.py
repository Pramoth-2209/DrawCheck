"""Extract dimension proposals from a drawing's original file.

PDFs are read from their text layer (no OCR needed for CAD exports). Image
drawings have no text layer and return an empty result with a clear message.
"""

import logging
from dataclasses import dataclass, field

import fitz

from app.services.parser import parse_dimensions

logger = logging.getLogger(__name__)


@dataclass
class ExtractionOutcome:
    method: str
    proposals: list[dict] = field(default_factory=list)
    message: str = ""


def extract_from_pdf(
    data: bytes,
    image_width: int,
    image_height: int,
) -> ExtractionOutcome:
    """Read page 1's text layer and return dimension proposals.

    Bounding boxes are converted from PDF points to pixels of the stored
    rasterized image so the UI can highlight them later.
    """
    proposals: list[dict] = []
    seen: set[tuple] = set()

    try:
        with fitz.open(stream=data, filetype="pdf") as doc:
            if doc.page_count == 0:
                return ExtractionOutcome("none", [], "The PDF has no pages.")

            page = doc.load_page(0)
            page_w = page.rect.width or 1.0
            page_h = page.rect.height or 1.0
            scale_x = (image_width / page_w) if image_width else 1.0
            scale_y = (image_height / page_h) if image_height else 1.0

            text_dict = page.get_text("dict")
            for block in text_dict.get("blocks", []):
                if block.get("type") != 0:
                    continue
                for line in block.get("lines", []):
                    text = "".join(span.get("text", "") for span in line.get("spans", []))
                    if not text.strip():
                        continue

                    x0, y0, x1, y1 = line.get("bbox", (0.0, 0.0, 0.0, 0.0))
                    for parsed in parse_dimensions(text):
                        key = (
                            parsed.kind,
                            parsed.nominal,
                            parsed.tol_plus,
                            parsed.tol_minus,
                            round(x0, 1),
                            round(y0, 1),
                        )
                        if key in seen:
                            continue
                        seen.add(key)
                        proposals.append(
                            {
                                "label": parsed.label,
                                "nominal": parsed.nominal,
                                "tol_plus": parsed.tol_plus,
                                "tol_minus": parsed.tol_minus,
                                "unit": parsed.unit,
                                "kind": parsed.kind,
                                "confidence": parsed.confidence,
                                "raw_text": parsed.raw_text,
                                "bbox_x": round(x0 * scale_x, 1),
                                "bbox_y": round(y0 * scale_y, 1),
                                "bbox_w": round((x1 - x0) * scale_x, 1),
                                "bbox_h": round((y1 - y0) * scale_y, 1),
                            }
                        )
    except Exception as exc:  # noqa: BLE001 - report as a domain outcome
        logger.warning("PDF text extraction failed: %s", exc)
        return ExtractionOutcome("none", [], f"Could not read the PDF text layer: {exc}")

    if not proposals:
        return ExtractionOutcome(
            "pdf_text",
            [],
            "No dimension callouts were found in the PDF text layer. Add dimensions manually.",
        )

    return ExtractionOutcome(
        "pdf_text",
        proposals,
        f"Found {len(proposals)} dimension callout(s) in the PDF text layer. "
        "Review and accept the ones you need.",
    )
