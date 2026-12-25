"""Populate the running app with a complete demo project.

Requires the backend to be running at http://127.0.0.1:8000.

Creates:
  - a PDF drawing with dimension callouts (extracted via the text layer)
  - three physical dimensions (plate length, width, hole diameter)
  - a calibrated capture from a synthetic photo
  - auto-detected features linked to dimensions + one manual measurement
  - an accuracy report (PDF + annotated image)

Usage:
    python scripts/seed_demo.py
"""

import sys

import cv2
import fitz
import httpx
import numpy as np

API = "http://127.0.0.1:8000/api/v1"
HEALTH = "http://127.0.0.1:8000/health"


def make_drawing_pdf() -> bytes:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((72, 60), "BRACKET PLATE - DEMO DRAWING", fontsize=16)
    y = 110
    for line in ["120 ±0.5", "Ø25", "2x Ø6", "R10", "45°", "SCALE 1:5", "REV 2"]:
        page.insert_text((72, y), line, fontsize=12)
        y += 26
    page.draw_rect(fitz.Rect(72, 320, 520, 620), width=1.5)
    data = doc.tobytes()
    doc.close()
    return data


def make_photo() -> bytes:
    """100 x 60 mm plate with a 20 mm hole and a 50 mm ArUco marker at 4 px/mm."""
    px_per_mm = 4.0
    marker_px = int(50 * px_per_mm)
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    marker = cv2.aruco.generateImageMarker(dictionary, 0, marker_px)

    img = np.full((1200, 1600, 3), 255, dtype=np.uint8)
    img[100 : 100 + marker_px, 100 : 100 + marker_px] = marker[:, :, None]
    x0, y0 = 600, 300
    cv2.rectangle(
        img, (x0, y0), (x0 + int(100 * px_per_mm), y0 + int(60 * px_per_mm)), (70, 70, 70), -1
    )
    cv2.circle(img, (800, 420), int(10 * px_per_mm), (255, 255, 255), -1)
    ok, buffer = cv2.imencode(".png", img)
    assert ok
    return buffer.tobytes()


def main() -> int:
    try:
        httpx.get(HEALTH, timeout=3).raise_for_status()
    except Exception:
        print("Backend is not running at http://127.0.0.1:8000. Start it first (e.g. .\\dev.ps1).")
        return 1

    # 1. Drawing
    response = httpx.post(
        f"{API}/drawings",
        files={"file": ("bracket-plate.pdf", make_drawing_pdf(), "application/pdf")},
        timeout=120,
    )
    response.raise_for_status()
    drawing_id = response.json()["id"]

    # 2. Extract dimension callouts from the PDF text layer and accept them
    proposals = httpx.post(f"{API}/drawings/{drawing_id}/extract", timeout=60).json()["proposals"]
    items = [
        {
            "label": proposal["label"],
            "nominal": proposal["nominal"],
            "tol_plus": proposal["tol_plus"],
            "tol_minus": proposal["tol_minus"],
            "unit": proposal["unit"],
            "kind": proposal["kind"],
            "source": "pdf_text",
            "confidence": proposal["confidence"],
            "bbox_x": proposal["bbox_x"],
            "bbox_y": proposal["bbox_y"],
            "bbox_w": proposal["bbox_w"],
            "bbox_h": proposal["bbox_h"],
            "raw_text": proposal["raw_text"],
        }
        for proposal in proposals
    ]
    httpx.post(
        f"{API}/drawings/{drawing_id}/dimensions/bulk", json={"items": items}, timeout=60
    ).raise_for_status()

    # 3. Physical dimensions of the part
    def add_dimension(
        label: str, nominal: float, tol_plus: float, tol_minus: float, kind: str = "linear"
    ):
        resp = httpx.post(
            f"{API}/drawings/{drawing_id}/dimensions",
            json={
                "label": label,
                "nominal": nominal,
                "tol_plus": tol_plus,
                "tol_minus": tol_minus,
                "kind": kind,
            },
        )
        resp.raise_for_status()
        return resp.json()

    dim_length = add_dimension("Plate length", 100, 2, 2)
    dim_width = add_dimension("Plate width", 60, 2, 2)
    dim_hole = add_dimension("Hole diameter", 20, 0.5, 0.5, kind="diameter")

    # 4. Capture + calibration
    response = httpx.post(
        f"{API}/drawings/{drawing_id}/captures",
        files={"file": ("plate-photo.png", make_photo(), "image/png")},
        data={"marker_size_mm": "50"},
        timeout=120,
    )
    response.raise_for_status()
    capture = response.json()
    capture_id = capture["id"]

    # 5. Auto-detect features and link them to dimensions
    features = httpx.post(f"{API}/captures/{capture_id}/detect", timeout=120).json()["features"]
    by_label = {feature["label"]: feature for feature in features}
    holes = [feature for feature in features if feature["kind"] == "diameter"]

    links = [
        (by_label["Outer length"]["id"], dim_length["id"]),
        (by_label["Outer width"]["id"], dim_width["id"]),
        (holes[0]["id"], dim_hole["id"]),
    ]
    for measurement_id, dimension_id in links:
        httpx.patch(
            f"{API}/measurements/{measurement_id}", json={"dimension_id": dimension_id}
        ).raise_for_status()

    # 6. Manual measurement for the 120 ±0.5 callout: 600 px at 5 px/mm = 120 mm
    dimensions = httpx.get(f"{API}/drawings/{drawing_id}/dimensions").json()
    dim_120 = next(item for item in dimensions if item["label"].startswith("120"))
    httpx.post(
        f"{API}/captures/{capture_id}/measurements",
        json={
            "dimension_id": dim_120["id"],
            "kind": "linear",
            "points": [[200, 200], [800, 200]],
            "label": "Overall length (manual)",
        },
    ).raise_for_status()

    # 7. Accuracy report
    report = httpx.post(f"{API}/captures/{capture_id}/reports", timeout=120).json()

    print("Demo data created:")
    print(f"  Drawing:  http://localhost:5173/drawings/{drawing_id}")
    print(f"  Capture:  http://localhost:5173/captures/{capture_id}")
    print(f"  Report:   http://localhost:5173/reports/{report['id']}")
    print(f"  PDF:      http://127.0.0.1:8000{report['pdf_url']}")
    print(f"  Summary:  {report['summary']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
