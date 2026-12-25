"""Measurement engine: detect features on a rectified image and compute distances.

All geometry works on the rectified top-down image, where 1 mm is a constant
number of pixels (``px_per_mm``). Distances are therefore plain Euclidean
distances divided by that scale.
"""

import logging
import math
from dataclasses import dataclass, field

import cv2
import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class DetectedFeature:
    kind: str
    value_mm: float
    points: list[list[float]]
    label: str
    confidence: float


@dataclass
class DetectionOutcome:
    features: list[DetectedFeature] = field(default_factory=list)
    message: str = ""


# --------------------------------------------------------------------------- #
# Primitives (shared by auto-detection and manual point picking)
# --------------------------------------------------------------------------- #
def distance_mm(p1: list[float], p2: list[float], px_per_mm: float) -> float:
    return math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / px_per_mm


def angle_deg(p1: list[float], p2: list[float], p3: list[float]) -> float:
    """Angle at ``p2`` formed by ``p1 - p2 - p3``, in degrees."""
    v1 = (p1[0] - p2[0], p1[1] - p2[1])
    v2 = (p3[0] - p2[0], p3[1] - p2[1])
    n1 = math.hypot(*v1)
    n2 = math.hypot(*v2)
    if n1 == 0 or n2 == 0:
        return 0.0
    cosine = max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (n1 * n2)))
    return math.degrees(math.acos(cosine))


def measure_points(kind: str, points: list[list[float]], px_per_mm: float) -> float:
    """Turn picked points into a millimetre (or degree) value."""
    if kind == "angle":
        if len(points) != 3:
            raise ValueError("An angle measurement needs exactly 3 points")
        return angle_deg(points[0], points[1], points[2])
    if len(points) != 2:
        raise ValueError("This measurement needs exactly 2 points")
    return distance_mm(points[0], points[1], px_per_mm)


# --------------------------------------------------------------------------- #
# Auto-detection
# --------------------------------------------------------------------------- #
def detect_features(
    image_bytes: bytes,
    px_per_mm: float,
    marker_rect: list[float] | None = None,
    min_hole_mm: float = 2.0,
) -> DetectionOutcome:
    """Find the outer outline and circular holes on a rectified capture."""
    buffer = np.frombuffer(image_bytes, dtype=np.uint8)
    image = cv2.imdecode(buffer, cv2.IMREAD_COLOR)
    if image is None:
        return DetectionOutcome(message="Could not decode the rectified image.")

    height, width = image.shape[:2]
    work = image.copy()

    # Mask out the calibration marker so it is not mistaken for the part.
    if marker_rect and len(marker_rect) == 4:
        x0, y0, x1, y1 = (int(round(value)) for value in marker_rect)
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(width, x1), min(height, y1)
        if x1 > x0 and y1 > y0:
            work[y0:y1, x0:x1] = (255, 255, 255)

    gray = cv2.cvtColor(work, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    _, binary = cv2.threshold(blurred, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel, iterations=2)
    binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel, iterations=1)

    contours, _ = cv2.findContours(binary, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return DetectionOutcome(message="No object outline found. Check lighting and contrast.")

    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    outer = contours[0]
    if cv2.contourArea(outer) < 0.001 * width * height:
        return DetectionOutcome(message="No object outline found. Check lighting and contrast.")

    features: list[DetectedFeature] = []

    # --- Outer bounding rectangle -----------------------------------------
    rect = cv2.minAreaRect(outer)
    box = cv2.boxPoints(rect)
    corners = [box[i] for i in range(4)]
    sides = [
        (i, float(np.linalg.norm(corners[(i + 1) % 4] - corners[i]))) for i in range(4)
    ]
    long_index = max(sides, key=lambda item: item[1])[0]
    short_index = min(sides, key=lambda item: item[1])[0]

    def _side_points(index: int) -> list[list[float]]:
        a = corners[index]
        b = corners[(index + 1) % 4]
        return [[float(a[0]), float(a[1])], [float(b[0]), float(b[1])]]

    features.append(
        DetectedFeature(
            kind="linear",
            value_mm=round(sides[long_index][1] / px_per_mm, 2),
            points=_side_points(long_index),
            label="Outer length",
            confidence=0.9,
        )
    )
    features.append(
        DetectedFeature(
            kind="linear",
            value_mm=round(sides[short_index][1] / px_per_mm, 2),
            points=_side_points(short_index),
            label="Outer width",
            confidence=0.9,
        )
    )

    # --- Holes (circular contours) ----------------------------------------
    min_hole_px = min_hole_mm * px_per_mm
    circles: list[tuple[float, float, float]] = []
    for contour in contours[1:]:
        area = cv2.contourArea(contour)
        if area < math.pi * (min_hole_px / 2) ** 2:
            continue
        perimeter = cv2.arcLength(contour, True)
        if perimeter <= 0:
            continue
        circularity = 4 * math.pi * area / (perimeter * perimeter)
        if circularity < 0.85:
            continue
        (hx, hy), radius = cv2.minEnclosingCircle(contour)
        if radius < min_hole_px / 2:
            continue
        # Outline drawings produce concentric inner + outer rings: keep one.
        duplicate = any(
            math.hypot(hx - ox, hy - oy) < max(radius, other_radius) * 0.6
            for ox, oy, other_radius in circles
        )
        if duplicate:
            continue
        circles.append((hx, hy, radius))

    circles.sort(key=lambda circle: -circle[2])
    for index, (hx, hy, radius) in enumerate(circles, start=1):
        features.append(
            DetectedFeature(
                kind="diameter",
                value_mm=round(2 * radius / px_per_mm, 2),
                points=[[float(hx - radius), float(hy)], [float(hx + radius), float(hy)]],
                label=f"Hole {index}",
                confidence=0.8,
            )
        )

    return DetectionOutcome(
        features=features,
        message=f"Detected the outer outline and {len(circles)} hole(s).",
    )
