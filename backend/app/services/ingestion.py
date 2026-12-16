"""Drawing ingestion: turn an uploaded file into a normalized PNG + thumbnail.

PDFs are rasterized with PyMuPDF at a configurable DPI (300 by default) so the
resulting image is detailed enough for later dimension extraction.
"""

import logging
from dataclasses import dataclass

import fitz  # PyMuPDF

from app.core.config import settings
from app.services import storage
from app.utils.images import ImageProcessingError, make_thumbnail, normalize_image

logger = logging.getLogger(__name__)


class IngestionError(Exception):
    """Raised when an uploaded file cannot be turned into a usable image."""


@dataclass(frozen=True)
class IngestedDrawing:
    storage_name: str
    thumb_name: str
    page_count: int
    width_px: int
    height_px: int
    dpi: int


def _pdf_first_page_png(data: bytes, dpi: int) -> tuple[bytes, int]:
    try:
        with fitz.open(stream=data, filetype="pdf") as doc:
            if doc.page_count == 0:
                raise IngestionError("PDF contains no pages")
            page = doc.load_page(0)
            pixmap = page.get_pixmap(dpi=dpi, alpha=False)
            return pixmap.tobytes("png"), doc.page_count
    except IngestionError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise IngestionError(f"Could not read PDF: {exc}") from exc


def ingest(data: bytes, mime_type: str) -> IngestedDrawing:
    """Normalize an upload and persist the image + thumbnail."""
    if mime_type == "application/pdf":
        raw_png, page_count = _pdf_first_page_png(data, settings.pdf_render_dpi)
        fallback_dpi = settings.pdf_render_dpi
    else:
        raw_png, page_count, fallback_dpi = data, 1, 300

    try:
        normalized, width, height, dpi = normalize_image(
            raw_png,
            max_dimension=settings.max_image_dimension,
            fallback_dpi=fallback_dpi,
        )
        thumb = make_thumbnail(normalized, settings.thumbnail_size)
    except ImageProcessingError as exc:
        raise IngestionError(str(exc)) from exc

    storage_name = storage.save_bytes(normalized, ".png")
    thumb_name = storage.save_bytes(thumb, ".png")

    logger.info(
        "Ingested %s (%dx%d @ %d dpi, %d page(s)) -> %s",
        mime_type,
        width,
        height,
        dpi,
        page_count,
        storage_name,
    )

    return IngestedDrawing(
        storage_name=storage_name,
        thumb_name=thumb_name,
        page_count=page_count,
        width_px=width,
        height_px=height,
        dpi=dpi,
    )
