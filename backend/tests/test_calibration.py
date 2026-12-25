"""ArUco calibration and rectification tests."""

import cv2
import numpy as np

API = "/api/v1"


def _upload_drawing(client, png_bytes: bytes) -> int:
    response = client.post(
        f"{API}/drawings", files={"file": ("plate.png", png_bytes, "image/png")}
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _upload_capture(client, drawing_id: int, photo: bytes, marker_size_mm: float = 50.0):
    return client.post(
        f"{API}/drawings/{drawing_id}/captures",
        files={"file": ("photo.png", photo, "image/png")},
        data={"marker_size_mm": str(marker_size_mm)},
    )


def test_board_pdf(client):
    response = client.get(f"{API}/calibration/board", params={"marker_size_mm": 50})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    assert response.content.startswith(b"%PDF")


def test_capture_is_calibrated_and_rectified(client, png_bytes, marker_photo_bytes):
    drawing_id = _upload_drawing(client, png_bytes)

    response = _upload_capture(client, drawing_id, marker_photo_bytes)
    assert response.status_code == 201, response.text
    body = response.json()

    assert body["status"] == "calibrated"
    calibration = body["calibration"]
    assert calibration["markers_detected"] == 1
    assert len(calibration["homography"]) == 9
    # Synthetic photo is exactly 4 px/mm (200 px marker for 50 mm)...
    assert 3.8 <= calibration["source_px_per_mm"] <= 4.2
    # ...and the rectified image is produced at the 5 px/mm target scale.
    assert calibration["px_per_mm"] == 5.0
    assert calibration["quality_score"] > 0
    assert body["rectified_url"]

    rectified = client.get(f"{API}/captures/{body['id']}/file?variant=rectified")
    assert rectified.status_code == 200
    image = cv2.imdecode(np.frombuffer(rectified.content, np.uint8), cv2.IMREAD_COLOR)
    assert image is not None
    # 1600x1200 px at 4 px/mm = 400x300 mm -> 2000x1500 px at 5 px/mm.
    assert abs(image.shape[1] - 2000) <= 25
    assert abs(image.shape[0] - 1500) <= 25


def test_capture_without_marker_fails_gracefully(client, png_bytes):
    drawing_id = _upload_drawing(client, png_bytes)

    response = _upload_capture(client, drawing_id, png_bytes)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "failed"
    assert "marker" in body["error_message"].lower()
    assert body["calibration"] is None
    assert body["rectified_url"] is None


def test_capture_rejects_non_image(client, png_bytes):
    drawing_id = _upload_drawing(client, png_bytes)
    response = client.post(
        f"{API}/drawings/{drawing_id}/captures",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 415


def test_capture_rejects_bad_marker_size(client, png_bytes, marker_photo_bytes):
    drawing_id = _upload_drawing(client, png_bytes)
    response = _upload_capture(client, drawing_id, marker_photo_bytes, marker_size_mm=1.0)
    assert response.status_code == 422


def test_list_get_and_delete_capture(client, png_bytes, marker_photo_bytes):
    drawing_id = _upload_drawing(client, png_bytes)
    created = _upload_capture(client, drawing_id, marker_photo_bytes).json()

    listing = client.get(f"{API}/drawings/{drawing_id}/captures").json()
    assert len(listing) == 1
    assert listing[0]["id"] == created["id"]

    assert client.get(f"{API}/captures/{created['id']}").status_code == 200
    assert client.get(f"{API}/captures/{created['id']}/file?variant=original").status_code == 200

    assert client.delete(f"{API}/captures/{created['id']}").status_code == 204
    assert client.get(f"{API}/captures/{created['id']}").status_code == 404
