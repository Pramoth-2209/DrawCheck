"""ArUco calibration board generation, marker detection and rectification.

The marker is the bridge between pixels and millimetres:

    photo pixels --H--> millimetres (marker at origin) --shift--> rectified pixels

``H`` is a 3x3 homography computed from the four detected marker corners and
their known physical positions ``(0,0) (S,0) (S,S) (0,S)`` where ``S`` is the
printed marker side in millimetres.
"""

import logging
from dataclasses import dataclass, field

import cv2
import fitz
import numpy as np

logger = logging.getLogger(__name__)

DICTIONARY_ID = cv2.aruco.DICT_4X4_50
MM_PER_INCH = 25.4
PT_PER_INCH = 72.0


def _dictionary():
    return cv2.aruco.getPredefinedDictionary(DICTIONARY_ID)


# --------------------------------------------------------------------------- #
# Board generation
# --------------------------------------------------------------------------- #
def generate_marker_png(marker_id: int = 0, side_px: int = 800) -> bytes:
    marker = cv2.aruco.generateImageMarker(_dictionary(), marker_id, side_px)
    ok, buffer = cv2.imencode(".png", marker)
    if not ok:
        raise RuntimeError("Could not encode ArUco marker")
    return buffer.tobytes()


def generate_board_pdf(marker_size_mm: float = 50.0, marker_id: int = 0) -> bytes:
    """A4 PDF containing one marker printed at exactly ``marker_size_mm``."""
    page_w, page_h = 595.0, 842.0  # A4 portrait, points
    size_pt = marker_size_mm * PT_PER_INCH / MM_PER_INCH

    doc = fitz.open()
    try:
        page = doc.new_page(width=page_w, height=page_h)
        x = (page_w - size_pt) / 2.0
        y = 180.0

        # White quiet zone so the marker is detectable on any surface.
        pad = 18.0
        page.draw_rect(
            fitz.Rect(x - pad, y - pad, x + size_pt + pad, y + size_pt + pad),
            color=None,
            fill=(1, 1, 1),
        )
        page.insert_image(
            fitz.Rect(x, y, x + size_pt, y + size_pt),
            stream=generate_marker_png(marker_id, 1000),
        )

        page.insert_text((72, 80), "DrawCheck - ArUco calibration marker", fontsize=18)
        page.insert_text(
            (72, 112),
            f"Print at 100% scale (turn off 'fit to page'). Marker side = {marker_size_mm:g} mm.",
            fontsize=11,
        )
        page.insert_text(
            (72, 132),
            "Place the marker flat on the same plane as the part, fully visible in the photo.",
            fontsize=11,
        )
        page.insert_text(
            (72, y + size_pt + 56),
            f"Marker ID {marker_id}  |  dictionary DICT_4X4_50  |  side {marker_size_mm:g} mm",
            fontsize=10,
        )
        return doc.tobytes()
    finally:
        doc.close()


# --------------------------------------------------------------------------- #
# Detection + rectification
# --------------------------------------------------------------------------- #
@dataclass
class CalibrationResult:
    markers_detected: int = 0
    marker_px: float = 0.0
    sharpness: float = 0.0
    reprojection_error: float = 0.0
    quality_score: float = 0.0
    warnings: list[str] = field(default_factory=list)
    homography: list[float] = field(default_factory=list)
    px_per_mm: float = 0.0
    source_px_per_mm: float = 0.0
    rectified_png: bytes | None = None
    rectified_width: int = 0
    rectified_height: int = 0
    marker_rect: list[float] | None = None
    error: str | None = None


def calibrate_and_rectify(
    image_bytes: bytes,
    marker_size_mm: float,
    px_per_mm_target: float = 5.0,
    max_dimension: int = 4000,
    min_marker_px: float = 80.0,
    min_sharpness: float = 100.0,
) -> CalibrationResult:
    """Detect the marker, compute the homography and produce a top-down image."""
    buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None:
        return CalibrationResult(error="Could not decode the image. Upload a valid JPG or PNG.")

    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())

    detector = cv2.aruco.ArucoDetector(_dictionary(), cv2.aruco.DetectorParameters())
    corners, ids, _ = detector.detectMarkers(gray)

    if ids is None or len(ids) == 0:
        return CalibrationResult(
            sharpness=round(sharpness, 2),
            quality_score=0.0,
            error=(
                "No ArUco marker detected. Make sure the printed marker is fully visible, "
                "flat, and in focus."
            ),
        )

    # Use the largest marker: closest to the camera means the most accurate corners.
    best_index = 0
    best_area = 0.0
    for index, corner in enumerate(corners):
        area = abs(cv2.contourArea(corner.reshape(4, 2).astype(np.float32)))
        if area > best_area:
            best_area = area
            best_index = index

    marker_corners = corners[best_index].reshape(4, 2).astype(np.float32)

    # Sub-pixel refinement of the four corners.
    criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.001)
    try:
        refined = cv2.cornerSubPix(
            gray, marker_corners.reshape(-1, 1, 2).copy(), (5, 5), (-1, -1), criteria
        )
        marker_corners = refined.reshape(4, 2)
    except cv2.error:  # pragma: no cover - refinement is best-effort
        pass

    side_lengths = [
        float(np.linalg.norm(marker_corners[(i + 1) % 4] - marker_corners[i]))
        for i in range(4)
    ]
    marker_px = float(np.mean(side_lengths))

    size = float(marker_size_mm)
    destination = np.array(
        [[0, 0], [size, 0], [size, size], [0, size]], dtype=np.float32
    )
    homography, _ = cv2.findHomography(marker_corners, destination, 0)
    if homography is None:
        return CalibrationResult(
            sharpness=round(sharpness, 2),
            markers_detected=int(len(ids)),
            error="Could not compute the perspective transform from the marker.",
        )
    homography = homography.astype(np.float64)

    # Rectify the whole photo into a top-down millimetre plane.
    height, width = gray.shape
    image_corners = np.array(
        [[0, 0], [width, 0], [width, height], [0, height]], dtype=np.float32
    ).reshape(-1, 1, 2)
    mm_corners = cv2.perspectiveTransform(image_corners, homography).reshape(-1, 2)
    min_xy = mm_corners.min(axis=0)
    max_xy = mm_corners.max(axis=0)
    span = max_xy - min_xy
    if span[0] <= 0 or span[1] <= 0:
        return CalibrationResult(
            sharpness=round(sharpness, 2),
            markers_detected=int(len(ids)),
            error="Degenerate perspective transform.",
        )

    px_per_mm = min(px_per_mm_target, max_dimension / float(max(span[0], span[1])))
    px_per_mm = max(px_per_mm, 0.5)
    out_w = max(1, int(round(float(span[0]) * px_per_mm)))
    out_h = max(1, int(round(float(span[1]) * px_per_mm)))

    shift = np.array(
        [
            [px_per_mm, 0.0, -float(min_xy[0]) * px_per_mm],
            [0.0, px_per_mm, -float(min_xy[1]) * px_per_mm],
            [0.0, 0.0, 1.0],
        ],
        dtype=np.float64,
    )
    transform = shift @ homography
    rectified = cv2.warpPerspective(
        image,
        transform,
        (out_w, out_h),
        flags=cv2.INTER_LINEAR,
        borderMode=cv2.BORDER_CONSTANT,
        borderValue=(255, 255, 255),
    )

    ok, encoded = cv2.imencode(".png", rectified)
    if not ok:
        return CalibrationResult(
            sharpness=round(sharpness, 2),
            markers_detected=int(len(ids)),
            error="Could not encode the rectified image.",
        )

    # Where the marker ended up in the rectified image (for masking later).
    marker_mm = np.array(
        [[0, 0], [size, 0], [size, size], [0, size]], dtype=np.float32
    )
    marker_px_points = (marker_mm - min_xy.astype(np.float32)) * px_per_mm
    mx0, my0 = marker_px_points.min(axis=0)
    mx1, my1 = marker_px_points.max(axis=0)
    pad = 0.02 * max(out_w, out_h)
    marker_rect = [
        float(max(0.0, mx0 - pad)),
        float(max(0.0, my0 - pad)),
        float(min(float(out_w), mx1 + pad)),
        float(min(float(out_h), my1 + pad)),
    ]

    # Quality gate -----------------------------------------------------------
    warnings: list[str] = []
    score = 100.0

    if marker_px < min_marker_px:
        score -= 35.0
        warnings.append(
            f"Marker is small in the photo ({marker_px:.0f} px). Move the camera closer "
            "or print a larger marker."
        )
    elif marker_px < min_marker_px * 1.5:
        score -= 15.0
        warnings.append(
            f"Marker is on the small side ({marker_px:.0f} px). More pixels per millimetre "
            "would improve accuracy."
        )

    if sharpness < min_sharpness:
        score -= 35.0
        warnings.append(
            f"Photo looks blurry (sharpness {sharpness:.0f}). Hold the camera steady and refocus."
        )
    elif sharpness < min_sharpness * 2:
        score -= 10.0
        warnings.append(
            f"Photo is slightly soft (sharpness {sharpness:.0f}). Sharper photos measure better."
        )

    score = max(0.0, min(100.0, score))

    return CalibrationResult(
        markers_detected=int(len(ids)),
        marker_px=round(marker_px, 2),
        sharpness=round(sharpness, 2),
        reprojection_error=0.0,
        quality_score=round(score, 1),
        warnings=warnings,
        homography=[float(value) for value in homography.reshape(-1)],
        px_per_mm=round(px_per_mm, 4),
        source_px_per_mm=round(marker_px / size, 4),
        rectified_png=encoded.tobytes(),
        rectified_width=out_w,
        rectified_height=out_h,
        marker_rect=marker_rect,
    )
