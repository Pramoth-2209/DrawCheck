"""Pydantic schemas for captures and calibrations."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.capture import CaptureStatus


class CalibrationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    marker_size_mm: float
    px_per_mm: float
    source_px_per_mm: float
    homography: list[float]
    markers_detected: int
    marker_px: float
    sharpness: float
    reprojection_error: float
    quality_score: float
    warnings: list[str]
    marker_rect: list[float] | None = None
    rectified_width: int | None = None
    rectified_height: int | None = None
    created_at: datetime


class CaptureRead(BaseModel):
    id: int
    drawing_id: int
    original_name: str
    mime_type: str
    size_bytes: int
    status: CaptureStatus
    error_message: str | None
    created_at: datetime

    original_url: str
    rectified_url: str | None
    calibration: CalibrationRead | None
