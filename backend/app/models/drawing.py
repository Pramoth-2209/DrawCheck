"""Drawing model — an uploaded reference drawing (image or PDF)."""

import enum
from datetime import UTC, datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.capture import Capture
    from app.models.dimension import Dimension


def utcnow() -> datetime:
    return datetime.now(UTC)


class DrawingStatus(str, enum.Enum):
    uploaded = "uploaded"
    processed = "processed"
    failed = "failed"


class Drawing(Base):
    __tablename__ = "drawings"

    id: Mapped[int] = mapped_column(primary_key=True)
    original_name: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100))
    size_bytes: Mapped[int] = mapped_column(Integer)

    page_count: Mapped[int] = mapped_column(Integer, default=1)
    width_px: Mapped[int | None] = mapped_column(Integer, nullable=True)
    height_px: Mapped[int | None] = mapped_column(Integer, nullable=True)
    dpi: Mapped[int | None] = mapped_column(Integer, nullable=True)

    storage_path: Mapped[str] = mapped_column(String(500))
    thumb_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    # The untouched upload. Needed to read the text layer of PDFs in M2.
    original_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    status: Mapped[DrawingStatus] = mapped_column(
        Enum(DrawingStatus, native_enum=False, length=20),
        default=DrawingStatus.uploaded,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    dimensions: Mapped[list["Dimension"]] = relationship(
        back_populates="drawing",
        cascade="all, delete-orphan",
    )
    captures: Mapped[list["Capture"]] = relationship(
        back_populates="drawing",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover - debugging helper
        return f"<Drawing id={self.id} name={self.original_name!r} status={self.status}>"
