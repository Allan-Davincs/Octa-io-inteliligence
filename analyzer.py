"""Image metadata inspection for the local Octa IO app."""

from __future__ import annotations

import io
import re
import warnings
from pathlib import PurePath
from typing import Any

from PIL import ExifTags, Image, UnidentifiedImageError

MAX_IMAGE_PIXELS = 40_000_000
MAX_METADATA_FIELDS = 30
MAX_METADATA_VALUE_LENGTH = 400

GENERATOR_SIGNATURES = {
    "Adobe Firefly": re.compile(r"\badobe\s+firefly\b|\bfirefly\b", re.IGNORECASE),
    "ComfyUI": re.compile(r"\bcomfyui\b", re.IGNORECASE),
    "DALL-E": re.compile(r"\bdall[\s-]?e\b", re.IGNORECASE),
    "FLUX": re.compile(r"\bflux(?:\s*\.\s*\d+)?\b", re.IGNORECASE),
    "Midjourney": re.compile(r"\bmidjourney\b", re.IGNORECASE),
    "NovelAI": re.compile(r"\bnovelai\b", re.IGNORECASE),
    "Stable Diffusion": re.compile(
        r"\bstable[\s_-]+diffusion\b|\bstability\.ai\b|\bautomatic1111\b",
        re.IGNORECASE,
    ),
}


class InvalidImageError(ValueError):
    """Raised when the supplied bytes are not a safe, supported image."""


def _display_value(value: Any) -> str | None:
    if isinstance(value, bytes):
        value = value.decode("utf-8", errors="replace")
    if not isinstance(value, str):
        return None

    value = " ".join(value.split())
    if not value:
        return None
    return value[:MAX_METADATA_VALUE_LENGTH]


def _safe_filename(filename: str) -> str:
    name = re.split(r"[\\/]", filename)[-1].strip()
    name = "".join(character for character in name if character.isprintable())
    return name[:160] or "uploaded image"


def analyze_image(image_bytes: bytes, filename: str = "uploaded image") -> dict[str, Any]:
    """Inspect an image's embedded text metadata without saving or uploading it."""
    if not image_bytes:
        raise InvalidImageError("The uploaded file is empty.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(image_bytes)) as image:
                width, height = image.size
                if width * height > MAX_IMAGE_PIXELS:
                    raise InvalidImageError(
                        f"This image is too large to inspect safely "
                        f"(limit: {MAX_IMAGE_PIXELS:,} pixels)."
                    )

                image_format = image.format or "Unknown"
                raw_fields: list[tuple[str, Any]] = list(image.info.items())
                exif = image.getexif()
                for tag_id, value in exif.items():
                    tag_name = ExifTags.TAGS.get(tag_id, str(tag_id))
                    raw_fields.append((str(tag_name), value))

        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(image_bytes)) as verification_image:
                verification_image.verify()
    except InvalidImageError:
        raise
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        UnidentifiedImageError,
        OSError,
        RuntimeError,
        ValueError,
    ) as error:
        raise InvalidImageError(
            "This file could not be read as a supported image. Try a PNG, JPEG, "
            "WebP, TIFF, or GIF image."
        ) from error

    metadata: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for field, raw_value in raw_fields:
        value = _display_value(raw_value)
        if value is None:
            continue
        entry = (str(field)[:80], value)
        if entry in seen:
            continue
        seen.add(entry)
        metadata.append({"field": entry[0], "value": entry[1]})
        if len(metadata) >= MAX_METADATA_FIELDS:
            break

    searchable_text = "\n".join(
        f"{entry['field']}: {entry['value']}" for entry in metadata
    )
    indicators = [
        generator
        for generator, signature in GENERATOR_SIGNATURES.items()
        if signature.search(searchable_text)
    ]

    return {
        "filename": _safe_filename(filename),
        "format": image_format,
        "width": width,
        "height": height,
        "metadata": metadata,
        "indicators": indicators,
        "assessment": (
            "AI-related metadata detected"
            if indicators
            else "No AI-related metadata detected"
        ),
        "caveat": (
            "Metadata can be edited or removed. A matching label is a clue, not "
            "proof; no matching label does not mean the image is human-made."
        ),
    }
