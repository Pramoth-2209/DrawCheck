"""Capture upload, calibration and file serving endpoints."""

import logging
import mimetypes

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_db
from app.core.config import settings
from app.models.capture import Calibration, Capture, CaptureStatus
from app.models.drawing import Drawing
from app.schemas.capture import CalibrationRead, CaptureRead
from app.services import storage
from app.services.aruco import calibrate_and_rectify

logger = logging.getLogger(__name__)

router = APIRouter(tags=["captures"])

CAPTURE_MIME_TYPES = ("image/jpeg", "image/png")
_EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png"}


def _capture_url(capture_id: int, variant: str) -> str:
    return f"{settings.api_v1_prefix}/captures/{capture_id}/file?variant={variant}"


def _to_read(capture: Capture) -> CaptureRead:
    calibration = capture.calibration
    return CaptureRead(
        id=capture.id,
        drawing_id=capture.drawing_id,
        original_name=capture.original_name,
        mime_type=capture.mime_type,
        size_bytes=capture.size_bytes,
        status=capture.status,
        error_message=capture.error_message,
        created_at=capture.created_at,
        original_url=_capture_url(capture.id, "original"),
        rectified_url=(
            _capture_url(capture.id, "rectified") if capture.rectified_path else None
        ),
        calibration=CalibrationRead.model_validate(calibration) if calibration else None,
    )


def _capture_or_404(db: Session, capture_id: int) -> Capture:
    capture = db.get(Capture, capture_id)
    if capture is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Capture not found")
    return capture


@router.post(
    "/drawings/{drawing_id}/captures",
    response_model=CaptureRead,
    status_code=status.HTTP_201_CREATED,
)
async def upload_capture(
    drawing_id: int,
    file: UploadFile = File(...),
    marker_size_mm: float = Form(50.0),
    db: Session = Depends(get_db),
) -> CaptureRead:
    """Upload a photo of the finished part and calibrate it with the ArUco marker."""
    if db.get(Drawing, drawing_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Drawing not found")

    mime = (file.content_type or "").lower().split(";")[0].strip()
    if mime not in CAPTURE_MIME_TYPES:
        guessed, _ = mimetypes.guess_type(file.filename or "")
        if guessed in CAPTURE_MIME_TYPES:
            mime = guessed
        else:
            raise HTTPException(
                status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
                "Unsupported image type. Use JPG or PNG.",
            )

    if not 10.0 <= marker_size_mm <= 500.0:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            "marker_size_mm must be between 10 and 500 mm",
        )

    data = await file.read()
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Uploaded file is empty")
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(
            status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            f"File is too large (max {settings.max_upload_mb} MB)",
        )

    original_path = storage.save_bytes(data, _EXTENSIONS.get(mime, ".png"))
    capture = Capture(
        drawing_id=drawing_id,
        original_name=(file.filename or "capture")[:255],
        mime_type=mime,
        size_bytes=len(data),
        original_path=original_path,
        status=CaptureStatus.uploaded,
    )

    result = calibrate_and_rectify(
        data,
        marker_size_mm=marker_size_mm,
        px_per_mm_target=settings.rectify_px_per_mm,
        max_dimension=settings.rectify_max_dimension,
        min_marker_px=settings.min_marker_px,
        min_sharpness=settings.min_sharpness,
    )

    if result.error or result.rectified_png is None:
        capture.status = CaptureStatus.failed
        capture.error_message = result.error or "Calibration failed"
        db.add(capture)
        db.commit()
        db.refresh(capture)
        logger.info("Capture calibration failed: %s", capture.error_message)
        return _to_read(capture)

    capture.rectified_path = storage.save_bytes(result.rectified_png, ".png")
    capture.status = CaptureStatus.calibrated
    capture.calibration = Calibration(
        marker_size_mm=marker_size_mm,
        px_per_mm=result.px_per_mm,
        source_px_per_mm=result.source_px_per_mm,
        homography=result.homography,
        markers_detected=result.markers_detected,
        marker_px=result.marker_px,
        sharpness=result.sharpness,
        reprojection_error=result.reprojection_error,
        quality_score=result.quality_score,
        warnings=result.warnings,
        marker_rect=result.marker_rect,
        rectified_width=result.rectified_width,
        rectified_height=result.rectified_height,
    )

    db.add(capture)
    db.commit()
    db.refresh(capture)
    logger.info(
        "Capture %s calibrated: %.2f px/mm, quality %.0f",
        capture.id,
        result.px_per_mm,
        result.quality_score,
    )
    return _to_read(capture)


@router.get("/drawings/{drawing_id}/captures", response_model=list[CaptureRead])
def list_captures(drawing_id: int, db: Session = Depends(get_db)) -> list[CaptureRead]:
    if db.get(Drawing, drawing_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Drawing not found")
    rows = db.scalars(
        select(Capture)
        .where(Capture.drawing_id == drawing_id)
        .options(selectinload(Capture.calibration))
        .order_by(Capture.id.desc())
    ).all()
    return [_to_read(capture) for capture in rows]


@router.get("/captures/{capture_id}", response_model=CaptureRead)
def get_capture(capture_id: int, db: Session = Depends(get_db)) -> CaptureRead:
    return _to_read(_capture_or_404(db, capture_id))


@router.get("/captures/{capture_id}/file")
def get_capture_file(
    capture_id: int,
    variant: str = Query("original", pattern="^(original|rectified)$"),
    db: Session = Depends(get_db),
) -> FileResponse:
    capture = _capture_or_404(db, capture_id)
    name = capture.rectified_path if variant == "rectified" else capture.original_path
    if not name or not storage.exists(name):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Capture file not found")
    media_type = "image/png" if variant == "rectified" else capture.mime_type
    return FileResponse(
        storage.resolve(name),
        media_type=media_type,
        headers={"Cache-Control": "private, max-age=3600"},
    )


@router.delete("/captures/{capture_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_capture(capture_id: int, db: Session = Depends(get_db)) -> None:
    capture = _capture_or_404(db, capture_id)
    for report in capture.reports:
        storage.delete(report.annotated_path, report.pdf_path)
    storage.delete(capture.original_path, capture.rectified_path)
    db.delete(capture)
    db.commit()
