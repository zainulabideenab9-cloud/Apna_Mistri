"""SQLite connection and schema initialization helpers."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from .. import config


def get_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Return a configured SQLite connection.

    Connections enable foreign-key enforcement, a 15-second busy timeout,
    WAL journaling and NORMAL synchronous mode for concurrent local workloads.
    SQLite may report a non-WAL journal mode for special databases such as
    ``:memory:``; file-backed application databases use WAL.
    """
    resolved_path = Path(db_path or config.DB_PATH).expanduser()
    if str(resolved_path) != ":memory:":
        resolved_path.parent.mkdir(parents=True, exist_ok=True)
        connection_target: str | Path = resolved_path
    else:
        connection_target = ":memory:"

    connection = sqlite3.connect(
        connection_target,
        timeout=15.0,
        check_same_thread=False,
    )
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 15000")
    connection.execute("PRAGMA journal_mode = WAL")
    connection.execute("PRAGMA synchronous = NORMAL")
    return connection


def initialize_schema(db_path: str | Path | None = None) -> None:
    """Create application tables using the checked-in schema.sql file."""
    schema_path = Path(__file__).with_name("schema.sql")
    if not schema_path.is_file():
        raise FileNotFoundError(f"Database schema file not found: {schema_path}")

    connection = get_connection(db_path)
    try:
        schema_sql = schema_path.read_text(encoding="utf-8")
        connection.executescript(schema_sql)
        connection.commit()
    finally:
        connection.close()
