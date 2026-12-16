"""Logging setup."""

import logging
from logging.config import dictConfig

from app.core.config import settings

LOG_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
            "datefmt": "%H:%M:%S",
        }
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "default",
        }
    },
    "root": {
        "handlers": ["console"],
        "level": "DEBUG" if settings.debug else "INFO",
    },
    "loggers": {
        # Third-party libraries are extremely chatty at DEBUG level.
        "python_multipart": {"level": "WARNING"},
        "multipart": {"level": "WARNING"},
        "PIL": {"level": "WARNING"},
        "httpx": {"level": "WARNING"},
        "httpcore": {"level": "WARNING"},
    },
}


def configure_logging() -> None:
    dictConfig(LOG_CONFIG)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
