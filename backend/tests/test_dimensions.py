"""Dimension CRUD and extraction endpoint tests."""

API = "/api/v1"


def _upload_pdf(client, data: bytes) -> int:
    response = client.post(
        f"{API}/drawings", files={"file": ("drawing.pdf", data, "application/pdf")}
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def _upload_png(client, data: bytes) -> int:
    response = client.post(
        f"{API}/drawings", files={"file": ("plate.png", data, "image/png")}
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_extract_from_pdf_text_layer(client, dimension_pdf_bytes):
    drawing_id = _upload_pdf(client, dimension_pdf_bytes)

    response = client.post(f"{API}/drawings/{drawing_id}/extract")
    assert response.status_code == 200
    body = response.json()

    assert body["method"] == "pdf_text"
    assert len(body["proposals"]) >= 5

    by_kind: dict[str, list[dict]] = {}
    for proposal in body["proposals"]:
        by_kind.setdefault(proposal["kind"], []).append(proposal)

    assert any(p["nominal"] == 120 and p["tol_plus"] == 0.5 for p in by_kind["linear"])
    assert any(p["nominal"] == 25 for p in by_kind["diameter"])
    assert any(p["nominal"] == 10 for p in by_kind["radius"])
    assert any(p["nominal"] == 45 for p in by_kind["angle"])

    # Title-block noise must not become a dimension.
    assert not any(p["nominal"] == 5 and p["kind"] == "linear" for p in body["proposals"])

    for proposal in body["proposals"]:
        assert proposal["bbox_w"] > 0
        assert proposal["bbox_h"] > 0


def test_extract_from_image_returns_guidance(client, png_bytes):
    drawing_id = _upload_png(client, png_bytes)

    body = client.post(f"{API}/drawings/{drawing_id}/extract").json()
    assert body["method"] == "none"
    assert body["proposals"] == []
    assert "manual" in body["message"].lower()


def test_manual_dimension_crud(client, png_bytes):
    drawing_id = _upload_png(client, png_bytes)

    created = client.post(
        f"{API}/drawings/{drawing_id}/dimensions",
        json={
            "label": "Overall length",
            "nominal": 120,
            "tol_plus": 0.2,
            "tol_minus": 0.1,
            "kind": "linear",
            "unit": "mm",
        },
    )
    assert created.status_code == 201, created.text
    dimension = created.json()
    assert dimension["source"] == "manual"
    assert dimension["nominal"] == 120

    listing = client.get(f"{API}/drawings/{drawing_id}/dimensions").json()
    assert len(listing) == 1

    updated = client.patch(
        f"{API}/dimensions/{dimension['id']}",
        json={"nominal": 125, "tol_plus": 0.5},
    )
    assert updated.status_code == 200
    assert updated.json()["nominal"] == 125
    assert updated.json()["tol_plus"] == 0.5
    assert updated.json()["tol_minus"] == 0.1  # untouched

    assert client.delete(f"{API}/dimensions/{dimension['id']}").status_code == 204
    assert client.get(f"{API}/drawings/{drawing_id}/dimensions").json() == []


def test_dimension_validation(client, png_bytes):
    drawing_id = _upload_png(client, png_bytes)

    bad_nominal = client.post(
        f"{API}/drawings/{drawing_id}/dimensions",
        json={"label": "bad", "nominal": -5},
    )
    assert bad_nominal.status_code == 422

    bad_tolerance = client.post(
        f"{API}/drawings/{drawing_id}/dimensions",
        json={"label": "bad", "nominal": 10, "tol_plus": -1},
    )
    assert bad_tolerance.status_code == 422

    empty_label = client.post(
        f"{API}/drawings/{drawing_id}/dimensions",
        json={"label": "", "nominal": 10},
    )
    assert empty_label.status_code == 422


def test_bulk_create(client, png_bytes):
    drawing_id = _upload_png(client, png_bytes)

    response = client.post(
        f"{API}/drawings/{drawing_id}/dimensions/bulk",
        json={
            "items": [
                {"label": "Length", "nominal": 120, "kind": "linear"},
                {"label": "Ø25", "nominal": 25, "kind": "diameter", "source": "pdf_text"},
            ]
        },
    )
    assert response.status_code == 201, response.text
    assert len(response.json()) == 2
    assert len(client.get(f"{API}/drawings/{drawing_id}/dimensions").json()) == 2


def test_deleting_drawing_cascades_dimensions(client, png_bytes):
    drawing_id = _upload_png(client, png_bytes)
    dimension_id = client.post(
        f"{API}/drawings/{drawing_id}/dimensions",
        json={"label": "Length", "nominal": 120},
    ).json()["id"]

    assert client.delete(f"{API}/drawings/{drawing_id}").status_code == 204
    assert client.delete(f"{API}/dimensions/{dimension_id}").status_code == 404


def test_dimension_404s(client, png_bytes):
    assert client.get(f"{API}/drawings/9999/dimensions").status_code == 404
    assert client.patch(f"{API}/dimensions/9999", json={"nominal": 5}).status_code == 404
    assert client.delete(f"{API}/dimensions/9999").status_code == 404
