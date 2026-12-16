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
