"""Real-socket smoke tests for NDJSON framing and the threaded TCP handler."""

from __future__ import annotations

import json
import shutil
import socket
import threading
from pathlib import Path
from typing import Iterator

import pytest

from app import config
from app.database.connection import initialize_schema
from app.database.seed_db import seed_database
from app.protocol.dispatcher import Dispatcher
from app.server import ApnaMistriRequestHandler, ThreadedTCPServer
from app.services.auth_service import AuthService


@pytest.fixture()
def seeded_db(tmp_path: Path) -> Path:
    """Create a temporary initialized database using the project's real seeds."""
    db_path = tmp_path / "socket-tests.sqlite3"
    seed_source = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()

    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(seed_source / filename, seed_dir / filename)

    initialize_schema(db_path)
    seed_database(db_path, seed_dir)
    return db_path


@pytest.fixture()
def running_server(seeded_db: Path) -> Iterator[tuple[str, int]]:
    """Start a real threaded TCP server on an OS-assigned ephemeral port."""
    dispatcher = Dispatcher(auth_service=AuthService(seeded_db))
    server = ThreadedTCPServer(("127.0.0.1", 0), ApnaMistriRequestHandler, dispatcher)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    try:
        yield host, port
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)


def _connect(host: str, port: int):
    sock = socket.create_connection((host, port), timeout=3)
    sock.settimeout(3)
    return sock, sock.makefile("rb")


def test_ping_round_trip_over_real_socket(running_server: tuple[str, int]) -> None:
    host, port = running_server
    sock, reader = _connect(host, port)
    try:
        sock.sendall(
            b'{"request_id":"ping-1","action":"system.ping","payload":{}}\n'
        )
        response = json.loads(reader.readline())
        assert response["request_id"] == "ping-1"
        assert response["success"] is True
        assert response["data"] == {"status": "ok"}
        assert response["error"] is None
    finally:
        reader.close()
        sock.close()


def test_two_sequential_requests_on_one_connection(
    running_server: tuple[str, int],
) -> None:
    host, port = running_server
    sock, reader = _connect(host, port)
    try:
        for request_id in ("ping-1", "ping-2"):
            frame = (
                '{"request_id":"'
                + request_id
                + '","action":"system.ping","payload":{}}\n'
            ).encode("utf-8")
            sock.sendall(frame)
            response = json.loads(reader.readline())
            assert response["request_id"] == request_id
            assert response["success"] is True
            assert response["data"] == {"status": "ok"}
    finally:
        reader.close()
        sock.close()


def test_response_frame_ends_with_real_newline(
    running_server: tuple[str, int],
) -> None:
    host, port = running_server
    sock, reader = _connect(host, port)
    try:
        sock.sendall(
            b'{"request_id":"newline-1","action":"system.ping","payload":{}}\n'
        )
        raw_response = reader.readline()
        assert raw_response.endswith(b"\n")
        assert not raw_response.endswith(b"\\n")
    finally:
        reader.close()
        sock.close()


def test_oversized_frame_returns_message_too_large(
    running_server: tuple[str, int],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    host, port = running_server
    monkeypatch.setattr(config, "MAX_MESSAGE_BYTES", 64)
    sock, reader = _connect(host, port)
    try:
        sock.sendall(b"x" * 100 + b"\n")
        response = json.loads(reader.readline())
        assert response["request_id"] is None
        assert response["success"] is False
        assert response["data"] is None
        assert response["error"]["code"] == "MESSAGE_TOO_LARGE"
        assert response["error"]["status"] == 413
    finally:
        reader.close()
        sock.close()
