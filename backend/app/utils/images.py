"""Image helpers: EXIF correction, resizing and thumbnails."""

from io import BytesIO

from PIL import Image, ImageOps

# Pillow refuses very large images by default; raise the guard a little.
Image.MAX_IMAGE_PIXELS = 200_000_000


class ImageProcessingError(Exception):
    """Raised when an image cannot be decoded or processed."""


def normalize_image(
    data: bytes,
    max_dimension: int,
    fallback_dpi: int = 300,
) -> tuple[bytes, int, int, int]:
    """Return ``(png_bytes, width, height, dpi)`` for a normalized image.

    - applies EXIF orientation (phone photos)
    - converts to RGB
    - downscales so the longest side is at most ``max_dimension``
    """
    try:
        with Image.open(BytesIO(data)) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "L"):
                img = img.convert("RGB")

            width, height = img.size
            if width == 0 or height == 0:
                raise ImageProcessingError("Image has zero dimensions")

            dpi_info = img.info.get("dpi")
            dpi = fallback_dpi
            if isinstance(dpi_info, tuple) and dpi_info and dpi_info[0]:
                dpi = int(round(float(dpi_info[0])))

            scale = min(1.0, max_dimension / max(width, height))
            if scale < 1.0:
                width = max(1, int(width * scale))
                height = max(1, int(height * scale))
                img = img.resize((width, height), Image.LANCZOS)

            buffer = BytesIO()
            img.save(buffer, format="PNG", optimize=True)
            return buffer.getvalue(), width, height, dpi
    except ImageProcessingError:
        raise
    except Exception as exc:  # noqa: BLE001 - surface a single domain error
        raise ImageProcessingError(f"Could not process image: {exc}") from exc


def make_thumbnail(data: bytes, size: int) -> bytes:
    """Return a PNG thumbnail whose longest side is ``size`` pixels."""
    try:
        with Image.open(BytesIO(data)) as img:
            img = img.convert("RGB")
            img.thumbnail((size, size), Image.LANCZOS)
            buffer = BytesIO()
            img.save(buffer, format="PNG", optimize=True)
            return buffer.getvalue()
    except Exception as exc:  # noqa: BLE001
        raise ImageProcessingError(f"Could not create thumbnail: {exc}") from exc
