"""Application configuration loaded from environment / .env."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "DrawCheck API"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    database_url: str = f"sqlite:///{(BASE_DIR / 'app.db').as_posix()}"
    storage_dir: Path = BASE_DIR / "storage"

    max_upload_mb: int = 20
    allowed_mime_types: tuple[str, ...] = (
        "image/jpeg",
        "image/png",
        "application/pdf",
    )

    pdf_render_dpi: int = 300
    max_image_dimension: int = 4000
    thumbnail_size: int = 400

    auto_create_tables: bool = True

    # M3 calibration & rectification
    rectify_px_per_mm: float = 5.0
    rectify_max_dimension: int = 4000
    min_marker_px: float = 80.0
    min_sharpness: float = 100.0
    default_marker_size_mm: float = 50.0

    cors_origins: tuple[str, ...] = (
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    )

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
