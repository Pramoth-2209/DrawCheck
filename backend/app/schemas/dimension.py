"""Pydantic schemas for dimensions and extraction."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.dimension import DimensionKind, DimensionSource


class DimensionBase(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    nominal: float = Field(gt=0)
    tol_plus: float = Field(default=0.0, ge=0)
    tol_minus: float = Field(default=0.0, ge=0)
    unit: str = Field(default="mm", min_length=1, max_length=10)
    kind: DimensionKind = DimensionKind.linear
    notes: str | None = None


class DimensionCreate(DimensionBase):
    source: DimensionSource = DimensionSource.manual
    confidence: float | None = Field(default=None, ge=0, le=1)
    bbox_x: float | None = None
    bbox_y: float | None = None
    bbox_w: float | None = None
    bbox_h: float | None = None
    raw_text: str | None = None


class DimensionUpdate(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=120)
    nominal: float | None = Field(default=None, gt=0)
    tol_plus: float | None = Field(default=None, ge=0)
    tol_minus: float | None = Field(default=None, ge=0)
    unit: str | None = Field(default=None, min_length=1, max_length=10)
    kind: DimensionKind | None = None
    notes: str | None = None


class DimensionRead(DimensionBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    drawing_id: int
    source: DimensionSource
    confidence: float | None
    bbox_x: float | None
    bbox_y: float | None
    bbox_w: float | None
    bbox_h: float | None
    raw_text: str | None
    created_at: datetime


class DimensionBulkCreate(BaseModel):
    items: list[DimensionCreate] = Field(min_length=1, max_length=200)


class ExtractionProposal(BaseModel):
    label: str
    nominal: float
    tol_plus: float
    tol_minus: float
    unit: str
    kind: DimensionKind
    confidence: float
    raw_text: str
    bbox_x: float | None = None
    bbox_y: float | None = None
    bbox_w: float | None = None
    bbox_h: float | None = None


class ExtractionResult(BaseModel):
    method: str
    proposals: list[ExtractionProposal]
    message: str
