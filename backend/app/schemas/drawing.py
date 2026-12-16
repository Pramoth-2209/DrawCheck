"""Pydantic schemas for drawings."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.drawing import DrawingStatus


class DrawingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_name: str
    mime_type: str
    size_bytes: int
    page_count: int
    width_px: int | None
    height_px: int | None
    dpi: int | None
    status: DrawingStatus
    error_message: str | None
    created_at: datetime

    file_url: str
    thumb_url: str | None


class DrawingList(BaseModel):
    items: list[DrawingRead]
    total: int
    page: int
    page_size: int


class DrawingStats(BaseModel):
    total: int
    processed: int
    failed: int
    uploaded: int
