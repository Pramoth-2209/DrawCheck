"""Pydantic schemas for accuracy reports."""

from datetime import datetime

from pydantic import BaseModel

from app.schemas.measurement import ComparisonItem, ComparisonSummary


class ReportRead(BaseModel):
    id: int
    capture_id: int
    drawing_id: int
    title: str
    summary: ComparisonSummary
    items: list[ComparisonItem]
    calibration: dict | None
    annotated_url: str | None
    pdf_url: str | None
    created_at: datetime
