"""Regression tests for SQLite and TCP dispatcher load hardening."""

from __future__ import annotations

from pathlib import Path

from app.database.connection import get_connection
from app.protocol.dispatcher import Dispatcher
from app.server import ThreadedTCPServer


def test_threaded_server_has_backlog_of_at_least_128() -> None:
    """The listening socket backlog should tolerate short connection bursts."""
    assert ThreadedTCPServer.request_queue_size >= 128


def test_fresh_connection_uses_wal_for_file_database(tmp_path: Path) -> None:
    """A new file-backed connection should report WAL journal mode."""
    db_path = tmp_path / "load-hardening.sqlite3"
    connection = get_connection(db_path)
    try:
        row = connection.execute("PRAGMA journal_mode").fetchone()
        assert row is not None
        assert str(row[0]).lower() == "wal"
        assert connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert connection.execute("PRAGMA busy_timeout").fetchone()[0] == 15000
        assert connection.execute("PRAGMA synchronous").fetchone()[0] == 1
    finally:
        connection.close()


def test_dispatcher_hides_unexpected_handler_exception() -> None:
    """Unexpected handler details stay out of the public response."""
    dispatcher = Dispatcher.__new__(Dispatcher)
    dispatcher._sessions = {}
    import threading

    dispatcher._session_lock = threading.Lock()
    dispatcher._handlers = {
        "system.ping": lambda payload, session: (_ for _ in ()).throw(
            RuntimeError("sensitive internal detail")
        )
    }

    response = dispatcher.dispatch(
        {"request_id": "load-hardening-1", "action": "system.ping", "payload": {}}
    )

    assert response == {
        "request_id": "load-hardening-1",
        "success": False,
        "data": None,
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "The server could not complete the request.",
            "status": 500,
        },
    }
    assert "sensitive internal detail" not in repr(response)
