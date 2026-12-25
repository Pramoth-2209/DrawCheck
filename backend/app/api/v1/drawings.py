"""Drawing upload, listing, preview and deletion endpoints."""

import logging
import mimetypes

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import settings
from app.models.drawing import Drawing, DrawingStatus
from app.schemas.drawing import DrawingList, DrawingRead, DrawingStats
from app.services import storage
from app.services.ingestion import IngestionError, ingest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/drawings", tags=["drawings"])

_EXTENSIONS = {"application/pdf": ".pdf", "image/jpeg": ".jpg", "image/png": ".png"}


# --------------------------------------------------------------------------- #
# Helpers
# --------------------------------------------------------------------------- #
def _file_url(drawing_id: int, variant: str | None = None) -> str:
    url = f"{settings.api_v1_prefix}/drawings/{drawing_id}/file"
    return f"{url}?variant={variant}" if variant else url


def _to_read(drawing: Drawing) -> DrawingRead:
    return DrawingRead(
        id=drawing.id,
        original_name=drawing.original_name,
        mime_type=drawing.mime_type,
        size_bytes=drawing.size_bytes,
        page_count=drawing.page_count,
        width_px=drawing.width_px,
        height_px=drawing.height_px,
        dpi=drawing.dpi,
        status=drawing.status,
        error_message=drawing.error_message,
        created_at=drawing.created_at,
        file_url=_file_url(drawing.id),
        thumb_url=_file_url(drawing.id, "thumb") if drawing.thumb_path else None,
    )


def _get_or_404(db: Session, drawing_id: int) -> Drawing:
    drawing = db.get(Drawing, drawing_id)
    if drawing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Drawing not found")
    return drawing


def _resolve_mime(upload: UploadFile) -> str:
    """Trust the declared content type, falling back to the file extension."""
    mime = (upload.content_type or "").lower().split(";")[0].strip()
    if mime in settings.allowed_mime_types:
        return mime
    guessed, _ = mimetypes.guess_type(upload.filename or "")
    if guessed in settings.allowed_mime_types:
        return guessed
    raise HTTPException(
        status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
        detail=f"Unsupported file type '{mime or 'unknown'}'. Allowed: JPG, PNG, PDF.",
    )


# --------------------------------------------------------------------------- #
# Endpoints
# --------------------------------------------------------------------------- #
@router.post("", response_model=DrawingRead, status_code=status.HTTP_201_CREATED)
async def upload_drawing(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> DrawingRead:
    """Upload a JPG/PNG/PDF drawing. PDFs are rasterized at 300 DPI."""
    mime = _resolve_mime(file)
    data = await file.read()

    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Uploaded file is empty")
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            f"File is too large (max {settings.max_upload_mb} MB)",
        )

    drawing = Drawing(
        original_name=(file.filename or "upload")[:255],
        mime_type=mime,
        size_bytes=len(data),
        storage_path="",
        status=DrawingStatus.uploaded,
    )

    # Keep the untouched upload: M2 reads the text layer of PDFs from it.
    original_name = storage.save_bytes(data, _EXTENSIONS.get(mime, ".bin"))

    try:
        result = ingest(data, mime)
    except IngestionError as exc:
        storage.delete(original_name)
        drawing.status = DrawingStatus.failed
        drawing.error_message = str(exc)
        db.add(drawing)
        db.commit()
        db.refresh(drawing)
        logger.warning("Ingestion failed for %s: %s", drawing.original_name, exc)
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            f"Could not process drawing: {exc}",
        ) from exc

    drawing.storage_path = result.storage_name
    drawing.thumb_path = result.thumb_name
    drawing.original_path = original_name
    drawing.page_count = result.page_count
    drawing.width_px = result.width_px
    drawing.height_px = result.height_px
    drawing.dpi = result.dpi
    drawing.status = DrawingStatus.processed

    db.add(drawing)
    db.commit()
    db.refresh(drawing)
    return _to_read(drawing)


@router.get("", response_model=DrawingList)
def list_drawings(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> DrawingList:
    total = db.scalar(select(func.count()).select_from(Drawing)) or 0
    rows = db.scalars(
        select(Drawing)
        .order_by(Drawing.created_at.desc(), Drawing.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return DrawingList(
        items=[_to_read(d) for d in rows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/stats", response_model=DrawingStats)
def drawing_stats(db: Session = Depends(get_db)) -> DrawingStats:
    rows = db.execute(select(Drawing.status, func.count()).group_by(Drawing.status)).all()
    counts = {status_value: count for status_value, count in rows}
    return DrawingStats(
        total=sum(counts.values()),
        processed=counts.get(DrawingStatus.processed, 0),
        failed=counts.get(DrawingStatus.failed, 0),
        uploaded=counts.get(DrawingStatus.uploaded, 0),
    )


@router.get("/{drawing_id}", response_model=DrawingRead)
def get_drawing(drawing_id: int, db: Session = Depends(get_db)) -> DrawingRead:
    return _to_read(_get_or_404(db, drawing_id))


@router.get("/{drawing_id}/file")
def get_drawing_file(
    drawing_id: int,
    variant: str = Query("original", pattern="^(original|thumb)$"),
    db: Session = Depends(get_db),
) -> FileResponse:
    drawing = _get_or_404(db, drawing_id)
    name = drawing.thumb_path if variant == "thumb" else drawing.storage_path

    if not name or not storage.exists(name):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Drawing file not found")

    return FileResponse(
        storage.resolve(name),
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=3600"},
    )


@router.delete("/{drawing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_drawing(drawing_id: int, db: Session = Depends(get_db)) -> None:
    drawing = _get_or_404(db, drawing_id)
    for capture in drawing.captures:
        for report in capture.reports:
            storage.delete(report.annotated_path, report.pdf_path)
        storage.delete(capture.original_path, capture.rectified_path)
    storage.delete(drawing.storage_path, drawing.thumb_path, drawing.original_path)
    db.delete(drawing)
    db.commit()
