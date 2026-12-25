"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging
from app.db.base import Base
from app.db.session import engine
from app.models import Drawing  # noqa: F401  (register models on Base.metadata)

logger = logging.getLogger(__name__)


def _warn_schema_drift() -> None:
    """Log a clear warning when the dev database is older than the models.

    ``create_all`` creates missing tables but never alters existing ones, so an
    old ``app.db`` would otherwise fail later with a confusing SQL error.
    """
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())
    problems: list[str] = []

    for table_name, table in Base.metadata.tables.items():
        if table_name not in existing_tables:
            problems.append(f"missing table {table_name}")
            continue
        actual = {column["name"] for column in inspector.get_columns(table_name)}
        missing = [column.name for column in table.columns if column.name not in actual]
        if missing:
            problems.append(f"{table_name}: missing {', '.join(missing)}")

    if problems:
        logger.warning(
            "Database schema is out of date (%s). Delete backend/app.db and "
            "backend/storage/* to reset the dev database, or run 'alembic upgrade head'.",
            "; ".join(problems),
        )


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    if settings.auto_create_tables:
        Base.metadata.create_all(bind=engine)
        _warn_schema_drift()
        logger.info("Database tables ensured at %s", settings.database_url)
    logger.info("%s ready", settings.app_name)
    yield


app = FastAPI(
    title=settings.app_name,
    description="Automated Drawing-Based Project Measurement and Accuracy Verification System",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.cors_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", tags=["root"])
def root() -> dict[str, str]:
    return {
        "app": settings.app_name,
        "docs": "/docs",
        "health": "/health",
        "api": settings.api_v1_prefix,
    }


@app.get("/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok", "app": settings.app_name, "version": "0.1.0"}


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )
