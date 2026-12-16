"""File storage on the local filesystem.

All files are stored under ``settings.storage_dir`` with generated UUID names.
User-supplied filenames never touch the filesystem, which removes path
traversal and collision risks.
"""

import uuid
from pathlib import Path

from app.core.config import settings


class StorageError(Exception):
    """Raised when a storage path is invalid or a file cannot be accessed."""


def storage_root() -> Path:
    root = settings.storage_dir
    root.mkdir(parents=True, exist_ok=True)
    return root.resolve()


def save_bytes(data: bytes, extension: str) -> str:
    """Persist ``data`` and return the generated file name."""
    if not extension.startswith("."):
        extension = f".{extension}"
    name = f"{uuid.uuid4().hex}{extension}"
    (storage_root() / name).write_bytes(data)
    return name


def resolve(name: str) -> Path:
    """Resolve a stored file name, refusing anything outside the storage root."""
    root = storage_root()
    path = (root / name).resolve()
    if path != root and root not in path.parents:
        raise StorageError(f"Invalid storage path: {name!r}")
    return path


def exists(name: str) -> bool:
    try:
        return resolve(name).is_file()
    except StorageError:
        return False


def delete(*names: str | None) -> None:
    """Best-effort deletion of stored files."""
    for name in names:
        if not name:
            continue
        try:
            resolve(name).unlink(missing_ok=True)
        except (StorageError, OSError):
            continue
