"""Measurement, auto-detection and comparison endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.capture import Capture, CaptureStatus
from app.models.dimension import Dimension, DimensionKind
from app.models.measurement import Measurement, MeasurementMethod
from app.schemas.measurement import (
    ComparisonItem,
    ComparisonResult,
    ComparisonSummary,
    DetectionResult,
    MeasurementCreate,
    MeasurementRead,
    MeasurementUpdate,
)
from app.services import storage
from app.services.comparison import compare_dimensions
from app.services.measurement import detect_features, measure_points

logger = logging.getLogger(__name__)

router = APIRouter(tags=["measurements"])


def _capture_or_404(db: Session, capture_id: int) -> Capture:
    capture = db.get(Capture, capture_id)
    if capture is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Capture not found")
    return capture


def _measurement_or_404(db: Session, measurement_id: int) -> Measurement:
    measurement = db.get(Measurement, measurement_id)
    if measurement is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Measurement not found")
    return measurement


def _require_calibrated(capture: Capture) -> None:
    if capture.status != CaptureStatus.calibrated or capture.calibration is None:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Capture is not calibrated. Upload a photo with a visible ArUco marker first.",
        )


def _check_dimension_belongs(db: Session, dimension_id: int, drawing_id: int) -> Dimension:
    dimension = db.get(Dimension, dimension_id)
    if dimension is None or dimension.drawing_id != drawing_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dimension not found on this drawing")
    return dimension


@router.post("/captures/{capture_id}/detect", response_model=DetectionResult)
def detect_capture_features(capture_id: int, db: Session = Depends(get_db)) -> DetectionResult:
    """Auto-detect the outer outline and holes, replacing previous auto results."""
    capture = _capture_or_404(db, capture_id)
    _require_calibrated(capture)

    if not capture.rectified_path or not storage.exists(capture.rectified_path):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Rectified image not found")

    calibration = capture.calibration
    data = storage.resolve(capture.rectified_path).read_bytes()
    outcome = detect_features(
        data,
        px_per_mm=calibration.px_per_mm,
        marker_rect=calibration.marker_rect,
    )

    # Replace only unlinked auto-detected features; keep manual ones and links.
    db.execute(
        delete(Measurement).where(
            Measurement.capture_id == capture_id,
            Measurement.method == MeasurementMethod.auto,
            Measurement.dimension_id.is_(None),
        )
    )

    created: list[Measurement] = []
    for feature in outcome.features:
        measurement = Measurement(
            capture_id=capture_id,
            method=MeasurementMethod.auto,
            kind=DimensionKind(feature.kind),
            value_mm=feature.value_mm,
            points=feature.points,
            label=feature.label,
            confidence=feature.confidence,
        )
        db.add(measurement)
        created.append(measurement)

    db.commit()
    for measurement in created:
        db.refresh(measurement)

    return DetectionResult(
        features=[MeasurementRead.model_validate(item) for item in created],
        message=outcome.message,
    )


@router.get("/captures/{capture_id}/measurements", response_model=list[MeasurementRead])
def list_measurements(capture_id: int, db: Session = Depends(get_db)) -> list[Measurement]:
    _capture_or_404(db, capture_id)
    return list(
        db.scalars(
            select(Measurement)
            .where(Measurement.capture_id == capture_id)
            .order_by(Measurement.id)
        ).all()
    )


@router.post(
    "/captures/{capture_id}/measurements",
    response_model=MeasurementRead,
    status_code=status.HTTP_201_CREATED,
)
def create_measurement(
    capture_id: int,
    payload: MeasurementCreate,
    db: Session = Depends(get_db),
) -> Measurement:
    """Create a manual measurement from picked points; the value is computed here."""
    capture = _capture_or_404(db, capture_id)
    _require_calibrated(capture)

    if payload.dimension_id is not None:
        _check_dimension_belongs(db, payload.dimension_id, capture.drawing_id)

    try:
        value = measure_points(
            payload.kind.value, payload.points, capture.calibration.px_per_mm
        )
    except ValueError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc

    measurement = Measurement(
        capture_id=capture_id,
        dimension_id=payload.dimension_id,
        method=MeasurementMethod.manual,
        kind=payload.kind,
        value_mm=round(value, 3),
        points=payload.points,
        label=payload.label,
    )
    db.add(measurement)
    db.commit()
    db.refresh(measurement)
    return measurement


@router.patch("/measurements/{measurement_id}", response_model=MeasurementRead)
def update_measurement(
    measurement_id: int,
    payload: MeasurementUpdate,
    db: Session = Depends(get_db),
) -> Measurement:
    measurement = _measurement_or_404(db, measurement_id)
    data = payload.model_dump(exclude_unset=True)

    if data.get("dimension_id") is not None:
        capture = db.get(Capture, measurement.capture_id)
        _check_dimension_belongs(db, data["dimension_id"], capture.drawing_id)

    for field, value in data.items():
        setattr(measurement, field, value)

    db.commit()
    db.refresh(measurement)
    return measurement


@router.delete("/measurements/{measurement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_measurement(measurement_id: int, db: Session = Depends(get_db)) -> None:
    measurement = _measurement_or_404(db, measurement_id)
    db.delete(measurement)
    db.commit()


@router.get("/captures/{capture_id}/comparison", response_model=ComparisonResult)
def get_comparison(capture_id: int, db: Session = Depends(get_db)) -> ComparisonResult:
    """Compare every drawing dimension against its linked measurement."""
    capture = _capture_or_404(db, capture_id)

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
    return ComparisonResult(
        capture_id=capture_id,
        drawing_id=capture.drawing_id,
        items=[ComparisonItem(**item) for item in items],
        summary=ComparisonSummary(**summary),
    )
