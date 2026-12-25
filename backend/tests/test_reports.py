"""Accuracy report generation and download tests."""

API = "/api/v1"


def _setup(client, png_bytes: bytes, marker_photo_bytes: bytes):
    drawing_id = client.post(
        f"{API}/drawings", files={"file": ("plate.png", png_bytes, "image/png")}
    ).json()["id"]
    capture = client.post(
        f"{API}/drawings/{drawing_id}/captures",
        files={"file": ("photo.png", marker_photo_bytes, "image/png")},
        data={"marker_size_mm": "50"},
    ).json()
    assert capture["status"] == "calibrated", capture
    return drawing_id, capture


def _add_dimension(client, drawing_id: int, **overrides):
    payload = {"label": "Length", "nominal": 100, "tol_plus": 1, "tol_minus": 1}
    payload.update(overrides)
    response = client.post(f"{API}/drawings/{drawing_id}/dimensions", json=payload)
    assert response.status_code == 201, response.text
    return response.json()


def _measure(client, capture_id: int, dimension_id: int, points=None):
    response = client.post(
        f"{API}/captures/{capture_id}/measurements",
        json={
            "dimension_id": dimension_id,
            "kind": "linear",
            "points": points or [[0, 0], [500, 0]],
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_generate_report(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    dimension = _add_dimension(client, drawing_id)
    _measure(client, capture["id"], dimension["id"])

    response = client.post(f"{API}/captures/{capture['id']}/reports")
    assert response.status_code == 201, response.text
    report = response.json()

    assert report["summary"]["passed"] == 1
    assert report["summary"]["pass_rate"] == 100.0
    assert len(report["items"]) == 1
    assert report["items"][0]["status"] == "pass"
    assert report["pdf_url"].endswith("/pdf")
    assert report["annotated_url"].endswith("/image")
    assert report["calibration"]["px_per_mm"] == 5.0


def test_report_pdf_download(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    dimension = _add_dimension(client, drawing_id)
    _measure(client, capture["id"], dimension["id"])
    report = client.post(f"{API}/captures/{capture['id']}/reports").json()

    pdf = client.get(f"{API}/reports/{report['id']}/pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")
    assert len(pdf.content) > 2000


def test_report_annotated_image(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    dimension = _add_dimension(client, drawing_id)
    _measure(client, capture["id"], dimension["id"])
    report = client.post(f"{API}/captures/{capture['id']}/reports").json()

    image = client.get(f"{API}/reports/{report['id']}/image")
    assert image.status_code == 200
    assert image.headers["content-type"] == "image/png"
    assert image.content.startswith(b"\x89PNG")


def test_report_json_export(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    dimension = _add_dimension(client, drawing_id)
    _measure(client, capture["id"], dimension["id"])
    report = client.post(f"{API}/captures/{capture['id']}/reports").json()

    response = client.get(f"{API}/reports/{report['id']}/json")
    assert response.status_code == 200
    body = response.json()
    assert body["summary"]["passed"] == 1
    assert len(body["items"]) == 1
    assert "attachment" in response.headers["content-disposition"]


def test_list_get_and_delete_report(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    dimension = _add_dimension(client, drawing_id)
    _measure(client, capture["id"], dimension["id"])
    report = client.post(f"{API}/captures/{capture['id']}/reports").json()

    listing = client.get(f"{API}/captures/{capture['id']}/reports").json()
    assert len(listing) == 1
    assert listing[0]["id"] == report["id"]

    assert client.get(f"{API}/reports/{report['id']}").status_code == 200
    assert client.delete(f"{API}/reports/{report['id']}").status_code == 204
    assert client.get(f"{API}/reports/{report['id']}").status_code == 404
    assert client.get(f"{API}/reports/{report['id']}/pdf").status_code == 404


def test_report_requires_calibrated_capture(client, png_bytes):
    drawing_id = client.post(
        f"{API}/drawings", files={"file": ("plate.png", png_bytes, "image/png")}
    ).json()["id"]
    failed = client.post(
        f"{API}/drawings/{drawing_id}/captures",
        files={"file": ("photo.png", png_bytes, "image/png")},
        data={"marker_size_mm": "50"},
    ).json()
    assert failed["status"] == "failed"

    response = client.post(f"{API}/captures/{failed['id']}/reports")
    assert response.status_code == 409


def test_report_is_a_snapshot(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    dimension = _add_dimension(client, drawing_id)
    _measure(client, capture["id"], dimension["id"])
    report = client.post(f"{API}/captures/{capture['id']}/reports").json()

    # Change the comparison after the report was generated.
    _add_dimension(client, drawing_id, label="Width", nominal=50)
    comparison = client.get(f"{API}/captures/{capture['id']}/comparison").json()
    assert comparison["summary"]["total"] == 2

    stored = client.get(f"{API}/reports/{report['id']}").json()
    assert stored["summary"]["total"] == 1
    assert len(stored["items"]) == 1


def test_deleting_capture_removes_reports(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    dimension = _add_dimension(client, drawing_id)
    _measure(client, capture["id"], dimension["id"])
    report = client.post(f"{API}/captures/{capture['id']}/reports").json()

    assert client.delete(f"{API}/captures/{capture['id']}").status_code == 204
    assert client.get(f"{API}/reports/{report['id']}").status_code == 404
    assert client.get(f"{API}/reports/{report['id']}/pdf").status_code == 404
