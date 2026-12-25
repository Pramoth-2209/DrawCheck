"""Capture and calibration models — the measured (physical) side."""

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.drawing import utcnow

if TYPE_CHECKING:
    from app.models.drawing import Drawing
    from app.models.measurement import Measurement
    from app.models.report import Report


class CaptureStatus(str, enum.Enum):
    uploaded = "uploaded"
    calibrated = "calibrated"
    failed = "failed"


class Capture(Base):
    """A photograph of the finished physical part."""

    __tablename__ = "captures"

    id: Mapped[int] = mapped_column(primary_key=True)
    drawing_id: Mapped[int] = mapped_column(
        ForeignKey("drawings.id", ondelete="CASCADE"), index=True
    )

    original_name: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(Integer)

    original_path: Mapped[str] = mapped_column(String(500))
    rectified_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    status: Mapped[CaptureStatus] = mapped_column(
        Enum(CaptureStatus, native_enum=False, length=20),
        default=CaptureStatus.uploaded,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    drawing: Mapped["Drawing"] = relationship(back_populates="captures")
    calibration: Mapped["Calibration | None"] = relationship(
        back_populates="capture",
        uselist=False,
        cascade="all, delete-orphan",
    )
    measurements: Mapped[list["Measurement"]] = relationship(
        back_populates="capture",
        cascade="all, delete-orphan",
    )
    reports: Mapped[list["Report"]] = relationship(
        back_populates="capture",
        cascade="all, delete-orphan",
    )


class Calibration(Base):
    """Result of detecting the ArUco marker and rectifying the photo."""

    __tablename__ = "calibrations"

    id: Mapped[int] = mapped_column(primary_key=True)
    capture_id: Mapped[int] = mapped_column(
        ForeignKey("captures.id", ondelete="CASCADE"), unique=True
    )

    marker_size_mm: Mapped[float] = mapped_column(Float)
    # Scale of the rectified top-down image (used for all later measurements).
    px_per_mm: Mapped[float] = mapped_column(Float)
    # Native scale of the original photo, derived from the marker.
    source_px_per_mm: Mapped[float] = mapped_column(Float, default=0.0)

    # 3x3 homography (row-major, 9 floats) mapping photo pixels -> millimetres.
    homography: Mapped[list[float]] = mapped_column(JSON)

    markers_detected: Mapped[int] = mapped_column(Integer, default=0)
    marker_px: Mapped[float] = mapped_column(Float, default=0.0)
    sharpness: Mapped[float] = mapped_column(Float, default=0.0)
    reprojection_error: Mapped[float] = mapped_column(Float, default=0.0)
    quality_score: Mapped[float] = mapped_column(Float, default=0.0)
    warnings: Mapped[list[str]] = mapped_column(JSON, default=list)

    # Where the marker sits in the rectified image [x0, y0, x1, y1] in pixels.
    # The measurement engine masks it out so it is never mistaken for the part.
    marker_rect: Mapped[list[float] | None] = mapped_column(JSON, nullable=True)
    rectified_width: Mapped[int | None] = mapped_column(Integer, nullable=True)
    rectified_height: Mapped[int | None] = mapped_column(Integer, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    capture: Mapped["Capture"] = relationship(back_populates="calibration")
