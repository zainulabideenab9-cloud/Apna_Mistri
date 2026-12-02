"""Threaded TCP server for newline-delimited JSON requests."""

from __future__ import annotations

import socketserver
from typing import Type

from . import config
from .protocol.dispatcher import Dispatcher
from .protocol.errors import ProtocolError, error_response
from .protocol.ndjson import decode_line, encode_message


class ApnaMistriRequestHandler(socketserver.StreamRequestHandler):
    """Handle multiple NDJSON request/response messages on one TCP connection."""

    dispatcher: Dispatcher

    def handle(self) -> None:
        self.request.settimeout(config.SOCKET_TIMEOUT_SECONDS)

        while True:
            try:
                line = self.rfile.readline(config.MAX_MESSAGE_BYTES + 1)
            except TimeoutError:
                return
            except OSError:
                return

            if not line:
                return

            request_id = None
            try:
                if len(line) > config.MAX_MESSAGE_BYTES:
                    response = error_response(
                        None,
                        "MESSAGE_TOO_LARGE",
                        "Message exceeds the configured size limit.",
                        status=413,
                    )
                    self.wfile.write(encode_message(response))
                    self.wfile.flush()
                    return

                request = decode_line(line, max_bytes=config.MAX_MESSAGE_BYTES)
                request_id = request.get("request_id")
                response = self.dispatcher.dispatch(request)
            except ProtocolError as exc:
                response = error_response(
                    request_id,
                    exc.code,
                    exc.message,
                    status=exc.status,
                )
            except Exception:
                response = error_response(
                    request_id,
                    "INTERNAL_ERROR",
                    "The server could not complete the request.",
                    status=500,
                )

            try:
                self.wfile.write(encode_message(response))
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError, OSError):
                return


class ThreadedTCPServer(socketserver.ThreadingMixIn, socketserver.TCPServer):
    """Thread-per-connection TCP server."""

    allow_reuse_address = True
    daemon_threads = True
    request_queue_size = 50

    def __init__(
        self,
        server_address: tuple[str, int],
        handler_class: Type[ApnaMistriRequestHandler],
        dispatcher: Dispatcher,
    ) -> None:
        self.dispatcher = dispatcher
        super().__init__(server_address, handler_class)

    def finish_request(self, request, client_address) -> None:
        # Each handler shares the dispatcher; its session map is protected by a lock.
        handler = self.RequestHandlerClass
        handler.dispatcher = self.dispatcher
        super().finish_request(request, client_address)


def main() -> None:
    dispatcher = Dispatcher()
    with ThreadedTCPServer(
        (config.HOST, config.PORT),
        ApnaMistriRequestHandler,
        dispatcher,
    ) as server:
        print(f"Apna Mistri TCP server listening on {config.HOST}:{config.PORT}")
        print("Protocol: one UTF-8 JSON object per line (NDJSON)")
        try:
            server.serve_forever(poll_interval=0.5)
        except KeyboardInterrupt:
            print("\nShutting down Apna Mistri TCP server...")


if __name__ == "__main__":
    main()
