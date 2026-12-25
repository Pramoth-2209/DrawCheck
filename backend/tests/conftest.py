"""Shared pytest fixtures: isolated database and storage per test."""

from io import BytesIO

import fitz
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.deps import get_db
from app.core.config import settings
from app.db.base import Base
from app.main import app
from app.models import Drawing  # noqa: F401  (register models)


@pytest.fixture()
def client(tmp_path, monkeypatch):
    """A TestClient backed by a throwaway SQLite file and storage folder."""
    monkeypatch.setattr(settings, "storage_dir", tmp_path / "storage")

    engine = create_engine(
        f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        connect_args={"check_same_thread": False},
    )
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    test_client = TestClient(app)
    try:
        yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def png_bytes() -> bytes:
    """A simple 800x600 drawing-like PNG."""
    img = Image.new("RGB", (800, 600), (245, 245, 245))
    draw = ImageDraw.Draw(img)
    draw.rectangle([100, 100, 700, 500], outline=(0, 0, 0), width=4)
    draw.ellipse([350, 250, 450, 350], outline=(0, 0, 0), width=3)
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


@pytest.fixture()
def pdf_bytes() -> bytes:
    """A one-page PDF with a text layer."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((72, 72), "BRACKET PLATE 120 x 80 mm")
    page.insert_text((72, 100), "HOLE 2x DIA 10")
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def dimension_pdf_bytes() -> bytes:
    """A PDF whose text layer contains a mix of dimension callouts and noise."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    lines = ["120 ±0.5", "Ø25", "2x Ø6", "R10", "45°", "SCALE 1:5", "REV 2"]
    y = 80
    for line in lines:
        page.insert_text((72, y), line, fontsize=12)
        y += 24
    data = doc.tobytes()
    doc.close()
    return data


@pytest.fixture()
def marker_photo_bytes() -> bytes:
    """A synthetic top-down photo: 50 mm ArUco marker + a 100x60 mm plate at 4 px/mm."""
    import cv2
    import numpy as np

    px_per_mm = 4.0
    marker_px = int(50 * px_per_mm)  # 200 px
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    marker = cv2.aruco.generateImageMarker(dictionary, 0, marker_px)

    img = np.full((1200, 1600, 3), 255, dtype=np.uint8)
    img[100 : 100 + marker_px, 100 : 100 + marker_px] = marker[:, :, None]

    x0, y0 = 600, 300
    cv2.rectangle(
        img,
        (x0, y0),
        (x0 + int(100 * px_per_mm), y0 + int(60 * px_per_mm)),
        (0, 0, 0),
        4,
    )
    # A 20 mm diameter hole inside the plate.
    cv2.circle(img, (800, 420), int(10 * px_per_mm), (0, 0, 0), 4)

    ok, buffer = cv2.imencode(".png", img)
    assert ok
    return buffer.tobytes()
