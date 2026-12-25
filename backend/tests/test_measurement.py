"""Measurement engine and comparison endpoint tests."""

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


def test_detect_features(client, png_bytes, marker_photo_bytes):
    _, capture = _setup(client, png_bytes, marker_photo_bytes)

    response = client.post(f"{API}/captures/{capture['id']}/detect")
    assert response.status_code == 200, response.text
    body = response.json()
    features = body["features"]

    labels = [feature["label"] for feature in features]
    assert "Outer length" in labels
    assert "Outer width" in labels

    length = next(feature for feature in features if feature["label"] == "Outer length")
    width = next(feature for feature in features if feature["label"] == "Outer width")
    holes = [feature for feature in features if feature["kind"] == "diameter"]

    # Synthetic plate is 100 x 60 mm with a 20 mm hole (line thickness adds ~1 mm).
    assert abs(length["value_mm"] - 100) <= 2.5, length["value_mm"]
    assert abs(width["value_mm"] - 60) <= 2.5, width["value_mm"]
    assert holes and abs(holes[0]["value_mm"] - 20) <= 2.5, holes

    assert all(feature["method"] == "auto" for feature in features)
    assert all(len(feature["points"]) == 2 for feature in features)


def test_detect_replaces_previous_auto_features(client, png_bytes, marker_photo_bytes):
    _, capture = _setup(client, png_bytes, marker_photo_bytes)

    first = client.post(f"{API}/captures/{capture['id']}/detect").json()["features"]
    second = client.post(f"{API}/captures/{capture['id']}/detect").json()["features"]
    listed = client.get(f"{API}/captures/{capture['id']}/measurements").json()

    assert len(first) == len(second) == len(listed)


def test_detect_requires_calibrated_capture(client, png_bytes):
    drawing_id = client.post(
        f"{API}/drawings", files={"file": ("plate.png", png_bytes, "image/png")}
    ).json()["id"]
    failed = client.post(
        f"{API}/drawings/{drawing_id}/captures",
        files={"file": ("photo.png", png_bytes, "image/png")},
        data={"marker_size_mm": "50"},
    ).json()
    assert failed["status"] == "failed"

    response = client.post(f"{API}/captures/{failed['id']}/detect")
    assert response.status_code == 409


def test_manual_measurement_and_passing_comparison(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    dimension = _add_dimension(client, drawing_id, nominal=100, tol_plus=1, tol_minus=1)

    # 500 px at 5 px/mm = 100 mm.
    response = client.post(
        f"{API}/captures/{capture['id']}/measurements",
        json={
            "dimension_id": dimension["id"],
            "kind": "linear",
            "points": [[100, 100], [600, 100]],
        },
    )
    assert response.status_code == 201, response.text
    measurement = response.json()
    assert measurement["method"] == "manual"
    assert abs(measurement["value_mm"] - 100.0) < 1e-6

    comparison = client.get(f"{API}/captures/{capture['id']}/comparison").json()
    item = comparison["items"][0]
    assert item["status"] == "pass"
    assert item["deviation"] == 0
    assert item["accuracy_pct"] == 100.0
    assert item["measurement_id"] == measurement["id"]
    assert comparison["summary"]["passed"] == 1
    assert comparison["summary"]["pass_rate"] == 100.0


def test_comparison_marks_fail_outside_tolerance(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    dimension = _add_dimension(client, drawing_id, nominal=100, tol_plus=1, tol_minus=1)

    # 515 px at 5 px/mm = 103 mm -> deviation +3 mm, outside ±1.
    client.post(
        f"{API}/captures/{capture['id']}/measurements",
        json={
            "dimension_id": dimension["id"],
            "kind": "linear",
            "points": [[0, 0], [515, 0]],
        },
    )

    comparison = client.get(f"{API}/captures/{capture['id']}/comparison").json()
    item = comparison["items"][0]
    assert item["status"] == "fail"
    assert item["deviation"] == 3.0
    assert item["accuracy_pct"] == 97.0
    assert comparison["summary"]["failed"] == 1
    assert comparison["summary"]["pass_rate"] == 0.0


def test_angle_measurement(client, png_bytes, marker_photo_bytes):
    _, capture = _setup(client, png_bytes, marker_photo_bytes)

    response = client.post(
        f"{API}/captures/{capture['id']}/measurements",
        json={"kind": "angle", "points": [[0, 0], [100, 0], [100, 100]]},
    )
    assert response.status_code == 201, response.text
    assert abs(response.json()["value_mm"] - 90.0) < 1e-6


def test_measurement_validation(client, png_bytes, marker_photo_bytes):
    _, capture = _setup(client, png_bytes, marker_photo_bytes)

    too_few = client.post(
        f"{API}/captures/{capture['id']}/measurements",
        json={"kind": "angle", "points": [[0, 0], [100, 0]]},
    )
    assert too_few.status_code == 422

    bad_point = client.post(
        f"{API}/captures/{capture['id']}/measurements",
        json={"kind": "linear", "points": [[0, 0, 0], [100, 0]]},
    )
    assert bad_point.status_code == 422


def test_link_and_unlink_measurement(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    dimension = _add_dimension(client, drawing_id, nominal=100)

    created = client.post(
        f"{API}/captures/{capture['id']}/measurements",
        json={"kind": "linear", "points": [[0, 0], [500, 0]]},
    ).json()
    assert created["dimension_id"] is None

    linked = client.patch(
        f"{API}/measurements/{created['id']}", json={"dimension_id": dimension["id"]}
    )
    assert linked.status_code == 200
    assert linked.json()["dimension_id"] == dimension["id"]

    comparison = client.get(f"{API}/captures/{capture['id']}/comparison").json()
    assert comparison["items"][0]["status"] == "pass"

    unlinked = client.patch(f"{API}/measurements/{created['id']}", json={"dimension_id": None})
    assert unlinked.json()["dimension_id"] is None
    comparison = client.get(f"{API}/captures/{capture['id']}/comparison").json()
    assert comparison["items"][0]["status"] == "unmeasured"


def test_deleting_dimension_unlinks_measurement(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    dimension = _add_dimension(client, drawing_id, nominal=100)
    measurement = client.post(
        f"{API}/captures/{capture['id']}/measurements",
        json={
            "dimension_id": dimension["id"],
            "kind": "linear",
            "points": [[0, 0], [500, 0]],
        },
    ).json()

    assert client.delete(f"{API}/dimensions/{dimension['id']}").status_code == 204

    listed = client.get(f"{API}/captures/{capture['id']}/measurements").json()
    assert len(listed) == 1
    assert listed[0]["id"] == measurement["id"]
    assert listed[0]["dimension_id"] is None


def test_deleting_capture_removes_measurements(client, png_bytes, marker_photo_bytes):
    _, capture = _setup(client, png_bytes, marker_photo_bytes)
    client.post(
        f"{API}/captures/{capture['id']}/measurements",
        json={"kind": "linear", "points": [[0, 0], [500, 0]]},
    )

    assert client.delete(f"{API}/captures/{capture['id']}").status_code == 204
    assert client.get(f"{API}/captures/{capture['id']}/measurements").status_code == 404


def test_measurement_404s(client, png_bytes, marker_photo_bytes):
    drawing_id, capture = _setup(client, png_bytes, marker_photo_bytes)
    other_drawing = client.post(
        f"{API}/drawings", files={"file": ("other.png", png_bytes, "image/png")}
    ).json()["id"]
    foreign_dimension = _add_dimension(client, other_drawing, nominal=50)

    response = client.post(
        f"{API}/captures/{capture['id']}/measurements",
        json={
            "dimension_id": foreign_dimension["id"],
            "kind": "linear",
            "points": [[0, 0], [500, 0]],
        },
    )
    assert response.status_code == 404
    assert client.patch(f"{API}/measurements/9999", json={"label": "x"}).status_code == 404
    assert client.delete(f"{API}/measurements/9999").status_code == 404
