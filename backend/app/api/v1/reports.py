"""Accuracy report generation, listing, download and deletion endpoints."""

import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.core.config import settings
from app.models.capture import Capture, CaptureStatus
from app.models.dimension import Dimension
from app.models.drawing import Drawing
from app.models.measurement import Measurement
from app.models.report import Report
from app.schemas.report import ReportRead
from app.services import storage
from app.services.comparison import compare_dimensions
from app.services.report import annotate_image, build_pdf

logger = logging.getLogger(__name__)

router = APIRouter(tags=["reports"])


def _to_read(report: Report) -> ReportRead:
    base = f"{settings.api_v1_prefix}/reports/{report.id}"
    return ReportRead(
        id=report.id,
        capture_id=report.capture_id,
        drawing_id=report.drawing_id,
        title=report.title,
        summary=report.summary,
        items=report.items,
        calibration=report.calibration,
        annotated_url=f"{base}/image" if report.annotated_path else None,
        pdf_url=f"{base}/pdf" if report.pdf_path else None,
        created_at=report.created_at,
    )


def _report_or_404(db: Session, report_id: int) -> Report:
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report not found")
    return report


@router.post(
    "/captures/{capture_id}/reports",
    response_model=ReportRead,
    status_code=status.HTTP_201_CREATED,
)
def generate_report(capture_id: int, db: Session = Depends(get_db)) -> ReportRead:
    """Snapshot the comparison, draw the annotated image and build the PDF."""
    capture = db.get(Capture, capture_id)
    if capture is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Capture not found")
    if (
        capture.status != CaptureStatus.calibrated
        or capture.calibration is None
        or not capture.rectified_path
    ):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Capture is not calibrated. Upload a photo with a visible ArUco marker first.",
        )

    drawing = db.get(Drawing, capture.drawing_id)
    dimensions = list(
        db.scalars(
            select(Dimension)
            .where(Dimension.drawing_id == capture.drawing_id)
            .order_by(Dimension.id)
        ).all()
    )
    measurements = list(
        db.scalars(
            select(Measurement)
            .where(Measurement.capture_id == capture_id)
            .order_by(Measurement.id)
        ).all()
    )

    items, summary = compare_dimensions(dimensions, measurements)

    calibration = capture.calibration
    calibration_snapshot = {
        "px_per_mm": calibration.px_per_mm,
        "source_px_per_mm": calibration.source_px_per_mm,
        "marker_size_mm": calibration.marker_size_mm,
        "markers_detected": calibration.markers_detected,
        "marker_px": calibration.marker_px,
        "sharpness": calibration.sharpness,
        "quality_score": calibration.quality_score,
        "warnings": calibration.warnings,
    }

    measurement_dicts = [
        {
            "id": measurement.id,
            "kind": measurement.kind.value,
            "value_mm": measurement.value_mm,
            "points": measurement.points,
            "label": measurement.label,
            "method": measurement.method.value,
        }
        for measurement in measurements
    ]

    now = datetime.now(UTC)
    title = f"{drawing.original_name} · {capture.original_name}"

    rectified_bytes = storage.resolve(capture.rectified_path).read_bytes()
    annotated = annotate_image(rectified_bytes, items, measurement_dicts, title, summary)

    pdf_bytes = build_pdf(
        title=title,
        drawing_name=drawing.original_name,
        capture_name=capture.original_name,
        generated_at=now,
        summary=summary,
        items=items,
        calibration=calibration_snapshot,
        annotated_png=annotated,
    )

    report = Report(
        capture_id=capture_id,
        drawing_id=capture.drawing_id,
        title=title,
        summary=summary,
        items=items,
        calibration=calibration_snapshot,
        annotated_path=storage.save_bytes(annotated, ".png"),
        pdf_path=storage.save_bytes(pdf_bytes, ".pdf"),
        created_at=now,
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    logger.info("Report %s generated for capture %s", report.id, capture_id)
    return _to_read(report)


@router.get("/captures/{capture_id}/reports", response_model=list[ReportRead])
def list_reports(capture_id: int, db: Session = Depends(get_db)) -> list[ReportRead]:
    if db.get(Capture, capture_id) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Capture not found")
    reports = db.scalars(
        select(Report).where(Report.capture_id == capture_id).order_by(Report.id.desc())
    ).all()
    return [_to_read(report) for report in reports]


@router.get("/reports/{report_id}", response_model=ReportRead)
def get_report(report_id: int, db: Session = Depends(get_db)) -> ReportRead:
    return _to_read(_report_or_404(db, report_id))


@router.get("/reports/{report_id}/pdf")
def download_report_pdf(report_id: int, db: Session = Depends(get_db)) -> FileResponse:
    report = _report_or_404(db, report_id)
    if not report.pdf_path or not storage.exists(report.pdf_path):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report PDF not found")
    return FileResponse(
        storage.resolve(report.pdf_path),
        media_type="application/pdf",
        filename=f"drawcheck-report-{report.id}.pdf",
    )


@router.get("/reports/{report_id}/image")
def get_report_image(report_id: int, db: Session = Depends(get_db)) -> FileResponse:
    report = _report_or_404(db, report_id)
    if not report.annotated_path or not storage.exists(report.annotated_path):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Report image not found")
    return FileResponse(
        storage.resolve(report.annotated_path),
        media_type="image/png",
        headers={"Cache-Control": "private, max-age=3600"},
    )


@router.get("/reports/{report_id}/json")
def download_report_json(report_id: int, db: Session = Depends(get_db)) -> JSONResponse:
    report = _report_or_404(db, report_id)
    payload = {
        "id": report.id,
        "title": report.title,
        "capture_id": report.capture_id,
        "drawing_id": report.drawing_id,
        "generated_at": report.created_at.isoformat(),
        "summary": report.summary,
        "items": report.items,
        "calibration": report.calibration,
    }
    return JSONResponse(
        content=payload,
        headers={
            "Content-Disposition": f'attachment; filename="drawcheck-report-{report.id}.json"'
        },
    )


@router.delete("/reports/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_report(report_id: int, db: Session = Depends(get_db)) -> None:
    report = _report_or_404(db, report_id)
    storage.delete(report.annotated_path, report.pdf_path)
    db.delete(report)
    db.commit()
