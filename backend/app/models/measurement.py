"""Measurement model — the measured (physical) side of the comparison."""

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, Enum, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.dimension import DimensionKind
from app.models.drawing import utcnow

if TYPE_CHECKING:
    from app.models.capture import Capture


class MeasurementMethod(str, enum.Enum):
    auto = "auto"
    manual = "manual"


class Measurement(Base):
    """A measured value on a rectified capture.

    ``points`` are in rectified-image pixels. ``dimension_id`` links the
    measurement to the drawing dimension it is meant to verify; auto-detected
    features start unlinked until the user assigns them.
    """

    __tablename__ = "measurements"

    id: Mapped[int] = mapped_column(primary_key=True)
    capture_id: Mapped[int] = mapped_column(
        ForeignKey("captures.id", ondelete="CASCADE"), index=True
    )
    dimension_id: Mapped[int | None] = mapped_column(
        ForeignKey("dimensions.id", ondelete="SET NULL"), nullable=True, index=True
    )

    method: Mapped[MeasurementMethod] = mapped_column(
        Enum(MeasurementMethod, native_enum=False, length=20),
        default=MeasurementMethod.manual,
    )
    kind: Mapped[DimensionKind] = mapped_column(
        Enum(DimensionKind, native_enum=False, length=20),
        default=DimensionKind.linear,
    )
    value_mm: Mapped[float] = mapped_column(Float)
    points: Mapped[list[list[float]]] = mapped_column(JSON, default=list)
    label: Mapped[str | None] = mapped_column(String(120), nullable=True)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    capture: Mapped["Capture"] = relationship(back_populates="measurements")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Measurement id={self.id} kind={self.kind} value={self.value_mm}>"
