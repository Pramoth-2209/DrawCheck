"""Report model — a saved snapshot of an accuracy verification."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import JSON, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.drawing import utcnow

if TYPE_CHECKING:
    from app.models.capture import Capture


class Report(Base):
    """A generated accuracy report.

    ``summary`` and ``items`` are snapshots of the comparison at generation
    time, so a report never changes when measurements are edited later.
    """

    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    capture_id: Mapped[int] = mapped_column(
        ForeignKey("captures.id", ondelete="CASCADE"), index=True
    )
    drawing_id: Mapped[int] = mapped_column(
        ForeignKey("drawings.id", ondelete="CASCADE"), index=True
    )

    title: Mapped[str] = mapped_column(String(200))
    summary: Mapped[dict] = mapped_column(JSON)
    items: Mapped[list[dict]] = mapped_column(JSON)
    calibration: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    annotated_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    pdf_path: Mapped[str | None] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow
    )

    capture: Mapped["Capture"] = relationship(back_populates="reports")
