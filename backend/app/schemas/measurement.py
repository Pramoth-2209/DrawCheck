"""Pydantic schemas for measurements and comparison results."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.dimension import DimensionKind
from app.models.measurement import MeasurementMethod


class MeasurementRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    capture_id: int
    dimension_id: int | None
    method: MeasurementMethod
    kind: DimensionKind
    value_mm: float
    points: list[list[float]]
    label: str | None
    confidence: float | None
    created_at: datetime


class MeasurementCreate(BaseModel):
    dimension_id: int | None = None
    kind: DimensionKind = DimensionKind.linear
    points: list[list[float]] = Field(min_length=2, max_length=3)
    label: str | None = Field(default=None, max_length=120)

    @field_validator("points")
    @classmethod
    def _each_point_is_xy(cls, value: list[list[float]]) -> list[list[float]]:
        for point in value:
            if len(point) != 2:
                raise ValueError("Each point must be [x, y]")
        return value


class MeasurementUpdate(BaseModel):
    dimension_id: int | None = None
    label: str | None = Field(default=None, max_length=120)


class DetectionResult(BaseModel):
    features: list[MeasurementRead]
    message: str


class ComparisonItem(BaseModel):
    dimension_id: int
    label: str
    kind: DimensionKind
    nominal: float
    tol_plus: float
    tol_minus: float
    unit: str
    measured: float | None
    deviation: float | None
    accuracy_pct: float | None
    status: str
    measurement_id: int | None


class ComparisonSummary(BaseModel):
    total: int
    measured: int
    passed: int
    failed: int
    unmeasured: int
    pass_rate: float | None
    max_abs_deviation: float | None
    rms_deviation: float | None
    overall_accuracy: float | None


class ComparisonResult(BaseModel):
    capture_id: int
    drawing_id: int
    items: list[ComparisonItem]
    summary: ComparisonSummary
