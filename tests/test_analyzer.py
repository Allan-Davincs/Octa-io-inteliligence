from __future__ import annotations

import io
import unittest

from PIL import Image, PngImagePlugin

from analyzer import InvalidImageError, analyze_image


def make_png(metadata: dict[str, str] | None = None) -> bytes:
    output = io.BytesIO()
    image = Image.new("RGB", (12, 8), color="white")
    png_info = PngImagePlugin.PngInfo()
    for key, value in (metadata or {}).items():
        png_info.add_text(key, value)
    image.save(output, format="PNG", pnginfo=png_info)
    return output.getvalue()


class AnalyzeImageTests(unittest.TestCase):
    def test_detects_generator_name_in_png_metadata(self) -> None:
        result = analyze_image(
            make_png({"parameters": "made with Stable Diffusion"}),
            "sample.png",
        )

        self.assertEqual(result["assessment"], "AI-related metadata detected")
        self.assertEqual(result["indicators"], ["Stable Diffusion"])
        self.assertEqual(result["width"], 12)
        self.assertEqual(result["height"], 8)

    def test_missing_generator_label_is_not_reported_as_human_made(self) -> None:
        result = analyze_image(make_png({"Description": "A landscape"}))

        self.assertEqual(result["assessment"], "No AI-related metadata detected")
        self.assertEqual(result["indicators"], [])
        self.assertIn("does not mean the image is human-made", result["caveat"])

    def test_rejects_non_image_bytes(self) -> None:
        with self.assertRaises(InvalidImageError):
            analyze_image(b"not an image")

    def test_sanitizes_path_from_filename(self) -> None:
        result = analyze_image(make_png(), r"C:\private\sample.png")

        self.assertEqual(result["filename"], "sample.png")


if __name__ == "__main__":
    unittest.main()
