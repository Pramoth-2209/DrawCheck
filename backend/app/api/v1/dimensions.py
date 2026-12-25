"""Dimension CRUD and extraction endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.dimension import Dimension
from app.models.drawing import Drawing
from app.models.measurement import Measurement
from app.schemas.dimension import (
    DimensionBulkCreate,
    DimensionCreate,
    DimensionRead,
    DimensionUpdate,
    ExtractionProposal,
    ExtractionResult,
)
from app.services import storage
from app.services.extraction import extract_from_pdf

router = APIRouter(tags=["dimensions"])


def _drawing_or_404(db: Session, drawing_id: int) -> Drawing:
    drawing = db.get(Drawing, drawing_id)
    if drawing is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Drawing not found")
    return drawing


def _dimension_or_404(db: Session, dimension_id: int) -> Dimension:
    dimension = db.get(Dimension, dimension_id)
    if dimension is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Dimension not found")
    return dimension


@router.get("/drawings/{drawing_id}/dimensions", response_model=list[DimensionRead])
def list_dimensions(drawing_id: int, db: Session = Depends(get_db)) -> list[Dimension]:
    _drawing_or_404(db, drawing_id)
    return list(
        db.scalars(
            select(Dimension)
            .where(Dimension.drawing_id == drawing_id)
            .order_by(Dimension.id)
        ).all()
    )


@router.post(
    "/drawings/{drawing_id}/dimensions",
    response_model=DimensionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_dimension(
    drawing_id: int,
    payload: DimensionCreate,
    db: Session = Depends(get_db),
) -> Dimension:
    _drawing_or_404(db, drawing_id)
    dimension = Dimension(drawing_id=drawing_id, **payload.model_dump())
    db.add(dimension)
    db.commit()
    db.refresh(dimension)
    return dimension


@router.post(
    "/drawings/{drawing_id}/dimensions/bulk",
    response_model=list[DimensionRead],
    status_code=status.HTTP_201_CREATED,
)
def bulk_create_dimensions(
    drawing_id: int,
    payload: DimensionBulkCreate,
    db: Session = Depends(get_db),
) -> list[Dimension]:
    _drawing_or_404(db, drawing_id)
    created = [Dimension(drawing_id=drawing_id, **item.model_dump()) for item in payload.items]
    db.add_all(created)
    db.commit()
    for dimension in created:
        db.refresh(dimension)
    return created


@router.post("/drawings/{drawing_id}/extract", response_model=ExtractionResult)
def extract_dimensions(drawing_id: int, db: Session = Depends(get_db)) -> ExtractionResult:
    """Propose dimensions from the drawing's text layer. Nothing is saved."""
    drawing = _drawing_or_404(db, drawing_id)

    if drawing.mime_type != "application/pdf":
        return ExtractionResult(
            method="none",
            proposals=[],
            message=(
                "This drawing is an image without a text layer. Add dimensions manually "
                "(OCR for scanned drawings is planned)."
            ),
        )

    if not drawing.original_path or not storage.exists(drawing.original_path):
        return ExtractionResult(
            method="none",
            proposals=[],
            message=(
                "The original PDF is not stored for this drawing. Re-upload it to enable "
                "text extraction."
            ),
        )

    data = storage.resolve(drawing.original_path).read_bytes()
    outcome = extract_from_pdf(data, drawing.width_px or 0, drawing.height_px or 0)
    return ExtractionResult(
        method=outcome.method,
        proposals=[ExtractionProposal(**proposal) for proposal in outcome.proposals],
        message=outcome.message,
    )


@router.patch("/dimensions/{dimension_id}", response_model=DimensionRead)
def update_dimension(
    dimension_id: int,
    payload: DimensionUpdate,
    db: Session = Depends(get_db),
) -> Dimension:
    dimension = _dimension_or_404(db, dimension_id)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(dimension, field, value)
    db.commit()
    db.refresh(dimension)
    return dimension


@router.delete("/dimensions/{dimension_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_dimension(dimension_id: int, db: Session = Depends(get_db)) -> None:
    dimension = _dimension_or_404(db, dimension_id)
    # Unlink measurements first (SQLite does not enforce ON DELETE SET NULL).
    db.execute(
        update(Measurement)
        .where(Measurement.dimension_id == dimension_id)
        .values(dimension_id=None)
    )
    db.delete(dimension)
    db.commit()
