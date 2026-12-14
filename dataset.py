"""Evaluate metadata clues against the local, labeled sample-image folders."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from analyzer import InvalidImageError, analyze_image

IMAGE_EXTENSIONS = {".bmp", ".gif", ".jpeg", ".jpg", ".png", ".tif", ".tiff", ".webp"}
MAX_IMAGES_PER_FOLDER = 100
LABEL_FOLDERS = {"ai_generated": "AI-generated", "real": "Real"}


class DatasetError(ValueError):
    """Raised when the labeled sample dataset cannot be evaluated safely."""


def _image_files(folder: Path) -> list[Path]:
    images: list[Path] = []
    for current, directory_names, file_names in os.walk(folder, followlinks=False):
        current_path = Path(current)
        directory_names[:] = sorted(
            name
            for name in directory_names
            if not (current_path / name).is_symlink()
        )
        for name in sorted(file_names):
            image_path = current_path / name
            if (
                image_path.suffix.lower() in IMAGE_EXTENSIONS
                and not image_path.is_symlink()
            ):
                images.append(image_path)
                if len(images) > MAX_IMAGES_PER_FOLDER:
                    raise DatasetError(
                        f"The {folder.name} folder has more than "
                        f"{MAX_IMAGES_PER_FOLDER} images. Reduce the folder size "
                        "before evaluating it."
                    )
    return images


def evaluate_dataset(dataset_root: Path) -> dict[str, Any]:
    """Check up to 100 images per label folder against metadata signatures."""
    root = Path(dataset_root)
    if not root.is_dir():
        raise DatasetError("The datasets folder is missing.")

    folders: dict[str, dict[str, Any]] = {}
    samples: list[dict[str, Any]] = []
    errors: list[dict[str, str]] = []
    image_count = 0
    correct_count = 0
    ai_total = 0
    ai_detected = 0
    real_total = 0
    real_false_positives = 0

    for folder_name, label in LABEL_FOLDERS.items():
        folder = root / folder_name
        if not folder.is_dir() or folder.is_symlink():
            raise DatasetError(f"The datasets/{folder_name} folder is missing.")

        class_samples = 0
        class_matches = 0
        try:
            image_paths = _image_files(folder)
        except OSError as error:
            raise DatasetError(
                f"The datasets/{folder_name} folder could not be read."
            ) from error

        for image_path in image_paths:
            try:
                if image_path.stat().st_size > 20 * 1024 * 1024:
                    raise InvalidImageError("Image is larger than 20 MB.")
                result = analyze_image(image_path.read_bytes(), image_path.name)
            except (OSError, InvalidImageError) as error:
                errors.append({"file": image_path.name, "error": str(error)})
                continue

            detected = bool(result["indicators"])
            matches_label = detected if folder_name == "ai_generated" else not detected
            class_samples += 1
            class_matches += int(matches_label)
            image_count += 1
            correct_count += int(matches_label)
            if folder_name == "ai_generated":
                ai_total += 1
                ai_detected += int(detected)
            else:
                real_total += 1
                real_false_positives += int(detected)

            samples.append(
                {
                    "file": str(image_path.relative_to(root)),
                    "label": label,
                    "detected": detected,
                    "indicators": result["indicators"],
                    "matches_label": matches_label,
                }
            )

        folders[folder_name] = {
            "label": label,
            "images_checked": class_samples,
            "matched": class_matches,
            "total_found": len(image_paths),
        }

    return {
        "folders": folders,
        "images_checked": image_count,
        "matches": correct_count,
        "match_rate_percent": round(correct_count * 100 / image_count)
        if image_count
        else None,
        "ai_detection_rate_percent": round(ai_detected * 100 / ai_total)
        if ai_total
        else None,
        "real_false_positive_rate_percent": round(
            real_false_positives * 100 / real_total
        )
        if real_total
        else None,
        "samples": samples,
        "errors": errors,
    }
