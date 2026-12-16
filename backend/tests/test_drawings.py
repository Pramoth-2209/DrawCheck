"""Drawing upload / listing / preview / delete tests."""

from io import BytesIO

from PIL import Image

API = "/api/v1/drawings"


def _upload(client, data: bytes, name: str, mime: str):
    return client.post(API, files={"file": (name, data, mime)})


def test_upload_png(client, png_bytes):
    response = _upload(client, png_bytes, "plate.png", "image/png")
    assert response.status_code == 201, response.text

    body = response.json()
    assert body["status"] == "processed"
    assert body["original_name"] == "plate.png"
    assert body["mime_type"] == "image/png"
    assert body["page_count"] == 1
    assert body["width_px"] == 800
    assert body["height_px"] == 600
    assert body["file_url"].endswith(f"/drawings/{body['id']}/file")
    assert body["thumb_url"].endswith("variant=thumb")


def test_upload_pdf_is_rasterized(client, pdf_bytes):
    response = _upload(client, pdf_bytes, "drawing.pdf", "application/pdf")
    assert response.status_code == 201, response.text

    body = response.json()
    assert body["status"] == "processed"
    assert body["page_count"] == 1
    assert body["dpi"] == 300
    # A4 at 300 DPI is ~2480x3508 px
    assert body["width_px"] > 2000
    assert body["height_px"] > 3000


def test_upload_rejects_unsupported_type(client):
    response = _upload(client, b"hello", "notes.txt", "text/plain")
    assert response.status_code == 415


def test_upload_rejects_empty_file(client):
    response = _upload(client, b"", "empty.png", "image/png")
    assert response.status_code == 400


def test_upload_corrupt_pdf_records_failure(client):
    response = _upload(client, b"not really a pdf", "broken.pdf", "application/pdf")
    assert response.status_code == 422

    stats = client.get(f"{API}/stats").json()
    assert stats["total"] == 1
    assert stats["failed"] == 1


def test_serve_original_and_thumbnail(client, png_bytes):
    drawing_id = _upload(client, png_bytes, "plate.png", "image/png").json()["id"]

    original = client.get(f"{API}/{drawing_id}/file")
    assert original.status_code == 200
    assert original.headers["content-type"] == "image/png"
    assert len(original.content) > 0

    thumb = client.get(f"{API}/{drawing_id}/file?variant=thumb")
    assert thumb.status_code == 200
    assert len(thumb.content) > 0

    with Image.open(BytesIO(original.content)) as original_img:
        original_size = original_img.size
    with Image.open(BytesIO(thumb.content)) as thumb_img:
        thumb_size = thumb_img.size

    assert max(thumb_size) <= 400
    assert thumb_size[0] < original_size[0]
    assert thumb_size[1] < original_size[1]


def test_list_and_stats(client, png_bytes):
    _upload(client, png_bytes, "a.png", "image/png")
    _upload(client, png_bytes, "b.png", "image/png")

    listing = client.get(API).json()
    assert listing["total"] == 2
    assert len(listing["items"]) == 2
    assert listing["page"] == 1

    stats = client.get(f"{API}/stats").json()
    assert stats == {"total": 2, "processed": 2, "failed": 0, "uploaded": 0}


def test_pagination(client, png_bytes):
    for index in range(3):
        _upload(client, png_bytes, f"p{index}.png", "image/png")

    first = client.get(API, params={"page": 1, "page_size": 2}).json()
    second = client.get(API, params={"page": 2, "page_size": 2}).json()

    assert len(first["items"]) == 2
    assert len(second["items"]) == 1
    assert first["total"] == 3


def test_get_single_and_404(client, png_bytes):
    drawing_id = _upload(client, png_bytes, "plate.png", "image/png").json()["id"]

    assert client.get(f"{API}/{drawing_id}").status_code == 200
    assert client.get(f"{API}/9999").status_code == 404


def test_delete_removes_record_and_files(client, png_bytes):
    drawing_id = _upload(client, png_bytes, "plate.png", "image/png").json()["id"]

    assert client.delete(f"{API}/{drawing_id}").status_code == 204
    assert client.get(f"{API}/{drawing_id}").status_code == 404
    assert client.get(f"{API}/{drawing_id}/file").status_code == 404
