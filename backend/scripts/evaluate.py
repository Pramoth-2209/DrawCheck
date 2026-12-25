"""Synthetic accuracy benchmark for the measurement pipeline.

Renders test parts with known ground-truth dimensions (filled plate + circular
hole + ArUco marker), runs them through the same calibration and detection code
the API uses, and reports MAE / MAPE / repeatability.

Writes ``docs/evaluation_results.md``.

Usage:
    python scripts/evaluate.py
"""

import sys
from datetime import date
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND.parent
sys.path.insert(0, str(BACKEND))

import cv2  # noqa: E402
import numpy as np  # noqa: E402

from app.services.aruco import calibrate_and_rectify  # noqa: E402
from app.services.measurement import detect_features  # noqa: E402

DICTIONARY = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
MARKER_MM = 50.0

# length_mm, width_mm, hole_mm, px_per_mm, rotation_deg, perspective_tilt
CASES = [
    (100, 60, 20, 4.0, 0.0, 0.0),
    (150, 80, 25, 3.5, 4.0, 0.02),
    (80, 50, 12, 4.5, -5.0, 0.02),
    (120, 70, 16, 4.0, 6.0, 0.03),
    (200, 100, 30, 3.0, -3.0, 0.015),
    (60, 40, 10, 5.0, 2.0, 0.01),
]

FEATURE_LABELS = (
    ("length", "Outer length"),
    ("width", "Outer width"),
    ("hole", "Hole diameter"),
)


def render_part(
    length_mm: float,
    width_mm: float,
    hole_mm: float,
    px_per_mm: float,
    angle_deg: float = 0.0,
    tilt: float = 0.0,
    noise: float = 0.0,
    seed: int = 0,
) -> bytes:
    """Render a synthetic top-down photo of a plate with a hole and a marker."""
    rng = np.random.default_rng(seed)
    margin = 20.0
    canvas_w_mm = margin + MARKER_MM + margin + length_mm + margin
    canvas_h_mm = margin + max(MARKER_MM, width_mm) + margin
    w = int(round(canvas_w_mm * px_per_mm))
    h = int(round(canvas_h_mm * px_per_mm))
    img = np.full((h, w, 3), 255, np.uint8)

    # ArUco marker
    marker_px = int(round(MARKER_MM * px_per_mm))
    marker = cv2.aruco.generateImageMarker(DICTIONARY, 0, marker_px)
    mx = int(round(margin * px_per_mm))
    my = int(round(margin * px_per_mm))
    img[my : my + marker_px, mx : mx + marker_px] = marker[:, :, None]

    # Filled part with a white circular hole
    x0 = int(round((margin + MARKER_MM + margin) * px_per_mm))
    y0 = int(round(margin * px_per_mm))
    x1 = x0 + int(round(length_mm * px_per_mm))
    y1 = y0 + int(round(width_mm * px_per_mm))
    cv2.rectangle(img, (x0, y0), (x1, y1), (70, 70, 70), -1)
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
    cv2.circle(img, (cx, cy), int(round(hole_mm / 2 * px_per_mm)), (255, 255, 255), -1)

    # Rotate the whole scene
    if angle_deg:
        matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle_deg, 1.0)
        img = cv2.warpAffine(img, matrix, (w, h), borderValue=(255, 255, 255))

    # Mild perspective tilt (simulates a hand-held camera)
    if tilt:
        src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
        d = tilt * min(w, h)
        dst = np.float32(
            [[d, d * 0.6], [w - d * 0.5, 0], [w, h], [d * 0.3, h - d * 0.8]]
        )
        matrix = cv2.getPerspectiveTransform(src, dst)
        img = cv2.warpPerspective(img, matrix, (w, h), borderValue=(255, 255, 255))

    if noise:
        img = np.clip(
            img.astype(np.float32) + rng.normal(0, noise, img.shape), 0, 255
        ).astype(np.uint8)

    ok, buffer = cv2.imencode(".png", img)
    assert ok
    return buffer.tobytes()


def measure(photo_bytes: bytes) -> dict | None:
    """Run calibration + detection and return the measured values in mm."""
    result = calibrate_and_rectify(photo_bytes, marker_size_mm=MARKER_MM)
    if result.error or result.rectified_png is None:
        return None
    outcome = detect_features(result.rectified_png, result.px_per_mm, result.marker_rect)
    by_label = {feature.label: feature.value_mm for feature in outcome.features}
    holes = [feature.value_mm for feature in outcome.features if feature.kind == "diameter"]
    return {
        "length": by_label.get("Outer length"),
        "width": by_label.get("Outer width"),
        "hole": holes[0] if holes else None,
        "px_per_mm": result.px_per_mm,
        "quality": result.quality_score,
    }


def main() -> int:
    rows = []
    errors = {"length": [], "width": [], "hole": []}
    pct_errors = {"length": [], "width": [], "hole": []}

    for index, (length, width, hole, px_per_mm, angle, tilt) in enumerate(CASES, start=1):
        photo = render_part(length, width, hole, px_per_mm, angle, tilt, noise=3.0, seed=index)
        measured = measure(photo)
        if measured is None or measured["length"] is None:
            print(f"Case {index}: FAILED to measure")
            continue

        err_l = measured["length"] - length
        err_w = measured["width"] - width
        err_h = (measured["hole"] - hole) if measured["hole"] is not None else float("nan")

        errors["length"].append(err_l)
        errors["width"].append(err_w)
        errors["hole"].append(err_h)
        pct_errors["length"].append(abs(err_l) / length * 100)
        pct_errors["width"].append(abs(err_w) / width * 100)
        pct_errors["hole"].append(abs(err_h) / hole * 100)

        rows.append(
            {
                "index": index,
                "length": length,
                "width": width,
                "hole": hole,
                "px_per_mm": px_per_mm,
                "angle": angle,
                "tilt": tilt,
                "det_l": measured["length"],
                "det_w": measured["width"],
                "det_h": measured["hole"],
                "err_l": err_l,
                "err_w": err_w,
                "err_h": err_h,
                "quality": measured["quality"],
            }
        )

    # Repeatability: 5 noisy renders of the same part
    repeat = {"length": [], "width": [], "hole": []}
    for seed in range(5):
        photo = render_part(100, 60, 20, 4.0, 0.0, 0.0, noise=6.0, seed=100 + seed)
        measured = measure(photo)
        if measured and measured["length"] is not None:
            repeat["length"].append(measured["length"])
            repeat["width"].append(measured["width"])
            if measured["hole"] is not None:
                repeat["hole"].append(measured["hole"])

    # ---- Console summary ---------------------------------------------------
    header = (
        f"{'#':>2}  {'truth LxWxH':>14}  {'det L':>8}  {'det W':>8}  "
        f"{'det H':>8}  {'err L':>7}  {'err W':>7}  {'err H':>7}"
    )
    print(header)
    for row in rows:
        print(
            f"{row['index']:>2}  {row['length']:>4}x{row['width']:<3}x{row['hole']:<3}   "
            f"{row['det_l']:>8.2f}  {row['det_w']:>8.2f}  {row['det_h']:>8.2f}  "
            f"{row['err_l']:>+7.2f}  {row['err_w']:>+7.2f}  {row['err_h']:>+7.2f}"
        )

    all_errors = errors["length"] + errors["width"] + errors["hole"]
    all_pct = pct_errors["length"] + pct_errors["width"] + pct_errors["hole"]
    overall_mae = sum(abs(e) for e in all_errors) / len(all_errors)
    overall_mape = sum(all_pct) / len(all_pct)
    overall_max = max(abs(e) for e in all_errors)
    print(
        f"\nOverall MAE: {overall_mae:.3f} mm | MAPE: {overall_mape:.3f}% | "
        f"Max abs error: {overall_max:.3f} mm"
    )
    for feature in ("length", "width", "hole"):
        mae = sum(abs(e) for e in errors[feature]) / len(errors[feature])
        mape = sum(pct_errors[feature]) / len(pct_errors[feature])
        print(f"  {feature:>6}: MAE {mae:.3f} mm, MAPE {mape:.3f}%")
    for feature in ("length", "width", "hole"):
        values = repeat[feature]
        mean = sum(values) / len(values)
        std = (sum((v - mean) ** 2 for v in values) / len(values)) ** 0.5
        print(f"  repeatability {feature:>6}: mean {mean:.3f} mm, std {std:.4f} mm")

    # ---- Markdown report ---------------------------------------------------
    lines = [
        "# Evaluation results",
        "",
        f"Generated by `backend/scripts/evaluate.py` on {date.today().isoformat()}.",
        "",
        "Synthetic benchmark: filled plates with a circular hole and a 50 mm ArUco",
        "marker, rendered at different scales, rotations and perspective tilts, then",
        "run through the same calibration + detection code used by the API.",
        "",
        "## Per-case results",
        "",
        "| # | Truth L × W × Ø (mm) | px/mm | Rotation | Tilt | Detected L | Error L "
        "| Detected W | Error W | Detected Ø | Error Ø |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['index']} | {row['length']} × {row['width']} × {row['hole']} "
            f"| {row['px_per_mm']} | {row['angle']:+.1f}° | {row['tilt']:.3f} "
            f"| {row['det_l']:.2f} | {row['err_l']:+.2f} "
            f"| {row['det_w']:.2f} | {row['err_w']:+.2f} "
            f"| {row['det_h']:.2f} | {row['err_h']:+.2f} |"
        )

    lines += [
        "",
        "## Error summary",
        "",
        "| Feature | MAE (mm) | MAPE (%) | Max abs error (mm) |",
        "|---|---|---|---|",
    ]
    for feature, label in FEATURE_LABELS:
        mae = sum(abs(e) for e in errors[feature]) / len(errors[feature])
        mape = sum(pct_errors[feature]) / len(pct_errors[feature])
        worst = max(abs(e) for e in errors[feature])
        lines.append(f"| {label} | {mae:.3f} | {mape:.3f} | {worst:.3f} |")
    lines.append(
        f"| **Overall** | **{overall_mae:.3f}** | **{overall_mape:.3f}** | **{overall_max:.3f}** |"
    )

    lines += [
        "",
        "## Repeatability",
        "",
        "Five noisy renders (Gaussian noise σ = 6) of the same 100 × 60 × 20 mm part at 4 px/mm.",
        "",
        "| Feature | Mean (mm) | Std dev (mm) |",
        "|---|---|---|",
    ]
    for feature, label in FEATURE_LABELS:
        values = repeat[feature]
        mean = sum(values) / len(values)
        std = (sum((v - mean) ** 2 for v in values) / len(values)) ** 0.5
        lines.append(f"| {label} | {mean:.3f} | {std:.4f} |")

    lines += [
        "",
        "## Notes",
        "",
        "- The synthetic photos are idealised (uniform lighting, sharp edges, flat part).",
        "  Real phone photos will show larger errors from shadows, lens distortion and",
        "  edge blur; the quality gate in M3 flags the worst cases.",
        "- Detection uses the outer contour of the part, so a real part with chamfers or",
        "  rounded corners will measure slightly smaller than its nominal bounding box.",
        "",
    ]

    output = PROJECT_ROOT / "docs" / "evaluation_results.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nWrote {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
