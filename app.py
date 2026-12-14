"""Run the Octa IO image metadata checker on localhost."""

from __future__ import annotations

import argparse
import base64
import binascii
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from analyzer import InvalidImageError, analyze_image
from dataset import DatasetError, evaluate_dataset

ROOT = Path(__file__).resolve().parent
INDEX_FILE = ROOT / "static" / "index.html"
MAX_IMAGE_BYTES = 20 * 1024 * 1024
MAX_REQUEST_BYTES = MAX_IMAGE_BYTES * 4 // 3 + 8192


class OctaIOHandler(BaseHTTPRequestHandler):
    server_version = "OctaIO"

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path != "/":
            self._send_json(404, {"error": "Not found."})
            return

        try:
            body = INDEX_FILE.read_bytes()
        except OSError:
            self._send_json(500, {"error": "The app interface could not be loaded."})
            return

        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self' blob: data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self' 'unsafe-inline'; connect-src 'self'; "
            "img-src 'self' blob: data:",
        )
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        if self.path == "/api/evaluate-dataset":
            try:
                result = evaluate_dataset(ROOT / "datasets")
            except DatasetError as error:
                self._send_json(400, {"error": str(error)})
                return
            self._send_json(200, result)
            return
        if self.path != "/api/analyze":
            self._send_json(404, {"error": "Not found."})
            return
        if self.headers.get_content_type() != "application/json":
            self._send_json(415, {"error": "Send the image using the app interface."})
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "Invalid request size."})
            return
        if content_length <= 0:
            self._send_json(400, {"error": "The request is empty."})
            return
        if content_length > MAX_REQUEST_BYTES:
            self._send_json(413, {"error": "Images must be 20 MB or smaller."})
            return

        try:
            request = json.loads(self.rfile.read(content_length))
            if not isinstance(request, dict):
                raise ValueError("Invalid request.")
            data_url = request.get("data")
            filename = request.get("filename", "uploaded image")
            if not isinstance(data_url, str) or not isinstance(filename, str):
                raise ValueError("Choose a valid image file.")
            prefix, separator, encoded_image = data_url.partition(";base64,")
            if not separator or not prefix.startswith("data:"):
                raise ValueError("Choose a valid image file.")
            image_bytes = base64.b64decode(encoded_image, validate=True)
            if len(image_bytes) > MAX_IMAGE_BYTES:
                self._send_json(413, {"error": "Images must be 20 MB or smaller."})
                return

            result = analyze_image(image_bytes, filename)
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError, binascii.Error) as error:
            message = (
                str(error)
                if isinstance(error, InvalidImageError)
                else "Choose a valid image file."
            )
            status = 400
            if isinstance(error, InvalidImageError) and "20 MB" in message:
                status = 413
            self._send_json(status, {"error": message})
            return

        self._send_json(200, result)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"Octa IO: {format % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Octa IO local image checker.")
    parser.add_argument("--port", type=int, default=8000, help="Local port (default: 8000)")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")

    server = ThreadingHTTPServer(("127.0.0.1", args.port), OctaIOHandler)
    print(f"Octa IO is running locally at http://127.0.0.1:{args.port}")
    print("Press Ctrl+C to stop. Uploaded images are analyzed in memory only.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nOcta IO stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
