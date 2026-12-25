"""Dimension model — the specified (drawing) side of the comparison."""

import enum
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.drawing import utcnow

if TYPE_CHECKING:
    from app.models.drawing import Drawing


class DimensionKind(str, enum.Enum):
    linear = "linear"
    diameter = "diameter"
    radius = "radius"
    angle = "angle"
    position = "position"
    other = "other"


class DimensionSource(str, enum.Enum):
    manual = "manual"
    pdf_text = "pdf_text"
    ocr = "ocr"


class Dimension(Base):
    """A single specified dimension.

    Tolerance convention: ``tol_minus`` is stored as a positive magnitude, so
    the acceptable range is ``[nominal - tol_minus, nominal + tol_plus]``.
    A symmetric tolerance ±0.5 is ``tol_plus=0.5, tol_minus=0.5``.
    """

    __tablename__ = "dimensions"

    id: Mapped[int] = mapped_column(primary_key=True)
    drawing_id: Mapped[int] = mapped_column(
        ForeignKey("drawings.id", ondelete="CASCADE"), index=True
    )

    label: Mapped[str] = mapped_column(String(120))
    nominal: Mapped[float] = mapped_column(Float)
    tol_plus: Mapped[float] = mapped_column(Float, default=0.0)
    tol_minus: Mapped[float] = mapped_column(Float, default=0.0)
    unit: Mapped[str] = mapped_column(String(10), default="mm")
    kind: Mapped[DimensionKind] = mapped_column(
        Enum(DimensionKind, native_enum=False, length=20),
        default=DimensionKind.linear,
    )

    source: Mapped[DimensionSource] = mapped_column(
        Enum(DimensionSource, native_enum=False, length=20),
        default=DimensionSource.manual,
    )
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Where the callout sits on the rasterized drawing (pixels).
    bbox_x: Mapped[float | None] = mapped_column(Float, nullable=True)
    bbox_y: Mapped[float | None] = mapped_column(Float, nullable=True)
    bbox_w: Mapped[float | None] = mapped_column(Float, nullable=True)
    bbox_h: Mapped[float | None] = mapped_column(Float, nullable=True)
    raw_text: Mapped[str | None] = mapped_column(String(255), nullable=True)

    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    drawing: Mapped["Drawing"] = relationship(back_populates="dimensions")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Dimension id={self.id} {self.label!r} nominal={self.nominal}>"
