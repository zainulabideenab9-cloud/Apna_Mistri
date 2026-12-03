"""Threaded TCP server implementing newline-delimited JSON request/response."""

from __future__ import annotations

import json
import socketserver
import threading
from typing import Any

from app import config
from app.protocol.dispatcher import Dispatcher


def encode_message(message: dict[str, Any]) -> bytes:
    """Encode one protocol object as a UTF-8 NDJSON frame."""
    return (json.dumps(message, ensure_ascii=False, separators=(",", ":")) + "\n").encode("utf-8")


class ThreadedTCPServer(socketserver.ThreadingTCPServer):
    """Thread-per-connection TCP server sharing one dispatcher instance."""

    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 128

    def __init__(
        self,
        server_address: tuple[str, int],
        RequestHandlerClass: type[socketserver.BaseRequestHandler],
        dispatcher: Dispatcher | None = None,
    ) -> None:
        self.dispatcher = dispatcher or Dispatcher()
        super().__init__(server_address, RequestHandlerClass)


class ApnaMistriRequestHandler(socketserver.StreamRequestHandler):
    """Read NDJSON requests and safely interleave pushed events with responses."""

    def setup(self) -> None:
        super().setup()
        self._write_lock = threading.Lock()
        self._unsubscribe = None
        broadcaster = getattr(self.server.dispatcher, "broadcaster", None)
        if broadcaster is not None:
            self._unsubscribe = broadcaster.subscribe(self._send_event)

    def finish(self) -> None:
        if self._unsubscribe is not None:
            self._unsubscribe()
            self._unsubscribe = None
        super().finish()

    def _send_message(self, message: dict[str, Any]) -> None:
        """Write one complete frame without interleaving concurrent events."""
        frame = encode_message(message)
        with self._write_lock:
            self.wfile.write(frame)
            self.wfile.flush()

    def _send_event(self, event: dict[str, Any]) -> None:
        """Write a broadcaster event using the same serialized socket writer."""
        try:
            self._send_message(event)
        except (BrokenPipeError, ConnectionError, OSError, ValueError):
            # A dead socket is pruned by EventBroadcaster when callback raises.
            raise

    def handle(self) -> None:
        """Process requests until the client closes or sends an invalid frame."""
        max_bytes = int(getattr(config, "MAX_MESSAGE_BYTES", 65536))
        timeout = float(getattr(config, "SOCKET_TIMEOUT_SECONDS", 60))
        self.request.settimeout(timeout)

        while True:
            try:
                raw = self.rfile.readline(max_bytes + 1)
            except (TimeoutError, OSError):
                break
            if not raw:
                break

            if len(raw) > max_bytes or not raw.endswith(b"\n"):
                self._send_message({
                    "request_id": None,
                    "success": False,
                    "data": None,
                    "error": {
                        "code": "MESSAGE_TOO_LARGE",
                        "message": "Request frame is invalid or too large.",
                        "status": 413,
                    },
                })
                break

            try:
                request = json.loads(raw.decode("utf-8"))
                response = self.server.dispatcher.dispatch(request)
            except (UnicodeDecodeError, json.JSONDecodeError):
                response = {
                    "request_id": None,
                    "success": False,
                    "data": None,
                    "error": {
                        "code": "INVALID_JSON",
                        "message": "Request must be valid UTF-8 JSON.",
                        "status": 400,
                    },
                }

            self._send_message(response)


def serve_forever(
    host: str = config.HOST,
    port: int = config.PORT,
    dispatcher: Dispatcher | None = None,
) -> None:
    """Run the threaded TCP server until interrupted."""
    with ThreadedTCPServer((host, port), ApnaMistriRequestHandler, dispatcher) as server:
        server.serve_forever()


if __name__ == "__main__":
    serve_forever()
