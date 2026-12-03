"""Stdlib-only HTTP bridge that forwards requests to the application Dispatcher."""
from __future__ import annotations

import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from .protocol.dispatcher import Dispatcher

MAX_BODY_BYTES = 64 * 1024
DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8080
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DASHBOARD_DIR = PROJECT_ROOT / "admin_dashboard"


def _error_response(code: str, message: str, status: int) -> dict[str, Any]:
    return {
        "request_id": None,
        "success": False,
        "data": None,
        "error": {"code": code, "message": message, "status": status},
    }


def create_server(
    dispatcher: Dispatcher | None = None,
    *,
    host: str = DEFAULT_HOST,
    port: int | None = None,
    dashboard_dir: str | Path | None = None,
) -> ThreadingHTTPServer:
    """Create a bridge server; one Dispatcher instance is shared by all requests."""
    shared_dispatcher = dispatcher or Dispatcher()
    static_dir = Path(dashboard_dir) if dashboard_dir else DEFAULT_DASHBOARD_DIR
    listen_port = int(os.environ.get("APNA_MISTRI_BRIDGE_PORT", DEFAULT_PORT)) if port is None else port

    class BridgeHandler(BaseHTTPRequestHandler):
        server_version = "ApnaMistriBridge/1.0"

        def _send_json(self, value: dict[str, Any], status: int = 200) -> None:
            encoded = json.dumps(value, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(encoded)

        def _send_file(self, filename: str, content_type: str) -> None:
            try:
                content = (static_dir / filename).read_bytes()
            except OSError:
                self.send_error(404, "Not Found")
                return
            self.send_response(200)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(content)

        def do_GET(self) -> None:  # noqa: N802 - stdlib handler API
            path = urlparse(self.path).path
            routes = {
                "/": ("index.html", "text/html; charset=utf-8"),
                "/app.js": ("app.js", "text/javascript; charset=utf-8"),
                "/styles.css": ("styles.css", "text/css; charset=utf-8"),
            }
            target = routes.get(path)
            if target is None:
                self.send_error(404, "Not Found")
                return
            self._send_file(*target)

        def do_POST(self) -> None:  # noqa: N802 - stdlib handler API
            if urlparse(self.path).path != "/api":
                self.send_error(404, "Not Found")
                return
            try:
                length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self._send_json(_error_response(
                    "INVALID_JSON", "Request body must contain valid JSON.", 400
                ), 400)
                return
            if length < 0:
                self._send_json(_error_response(
                    "INVALID_JSON", "Request body must contain valid JSON.", 400
                ), 400)
                return
            if length > MAX_BODY_BYTES:
                self._send_json(_error_response(
                    "MESSAGE_TOO_LARGE", "Request body exceeds 64 KB.", 413
                ), 413)
                return
            raw = self.rfile.read(length)
            try:
                request = json.loads(raw.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                self._send_json(_error_response(
                    "INVALID_JSON", "Request body must contain valid JSON.", 400
                ), 400)
                return
            if not isinstance(request, dict):
                self._send_json(_error_response(
                    "INVALID_JSON", "Request body must be a JSON object.", 400
                ), 400)
                return
            try:
                response = shared_dispatcher.dispatch(request)
            except Exception:
                response = _error_response(
                    "INTERNAL_ERROR", "The server could not complete the request.", 500
                )
            self._send_json(response)

        def log_message(self, format: str, *args: object) -> None:
            return

    return ThreadingHTTPServer((host, listen_port), BridgeHandler)


def main() -> None:
    """Run the local admin bridge with the configured port."""
    port = int(os.environ.get("APNA_MISTRI_BRIDGE_PORT", DEFAULT_PORT))
    server = create_server(host=DEFAULT_HOST, port=port)
    print(f"Apna Mistri admin bridge listening on http://{DEFAULT_HOST}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
