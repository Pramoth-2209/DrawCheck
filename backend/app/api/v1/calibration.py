"""Calibration helpers: printable ArUco board."""

from fastapi import APIRouter, Query
from fastapi.responses import Response

from app.services.aruco import generate_board_pdf

router = APIRouter(prefix="/calibration", tags=["calibration"])


@router.get("/board")
def download_board(
    marker_size_mm: float = Query(50.0, ge=10, le=200),
    marker_id: int = Query(0, ge=0, le=49),
) -> Response:
    """Return an A4 PDF with a marker printed at exactly ``marker_size_mm``."""
    pdf = generate_board_pdf(marker_size_mm=marker_size_mm, marker_id=marker_id)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": 'inline; filename="drawcheck-aruco-board.pdf"'},
    )
