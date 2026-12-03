"""Privacy-filtered audit event logging and administrator access."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError


_SENSITIVE_KEYS = {"password", "password_hash", "cnic", "token", "phone"}


def sanitize_event_data(data: Any) -> Any:
    """Recursively remove sensitive keys from dictionaries nested in lists."""
    if isinstance(data, dict):
        return {
            key: sanitize_event_data(value)
            for key, value in data.items()
            if str(key).casefold() not in _SENSITIVE_KEYS
        }
    if isinstance(data, list):
        return [sanitize_event_data(value) for value in data]
    if isinstance(data, tuple):
        return [sanitize_event_data(value) for value in data]
    return data


class EventLogService:
    """Write and list structured event-log records."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = db_path or DB_PATH

    @staticmethod
    def _require_admin(conn: Any, admin_user_id: int) -> None:
        if isinstance(admin_user_id, bool) or not isinstance(admin_user_id, int) or admin_user_id <= 0:
            raise ProtocolError("FORBIDDEN", "Administrator access is required.", status=403)
        row = conn.execute(
            "SELECT 1 FROM users WHERE user_id=? AND role='administrator' AND is_active=1",
            (admin_user_id,),
        ).fetchone()
        if row is None:
            raise ProtocolError("FORBIDDEN", "Administrator access is required.", status=403)

    @staticmethod
    def _parse_row(row: Any) -> dict[str, Any]:
        return {
            "event_id": row["event_id"],
            "actor_user_id": row["actor_user_id"],
            "event_type": row["event_type"],
            "entity_type": row["entity_type"],
            "entity_id": row["entity_id"],
            "data": sanitize_event_data(json.loads(row["event_data_json"] or "{}")),
            "created_at": row["created_at"],
        }

    def log_event(
        self, actor_user_id: int | None, event_type: str,
        entity_type: str | None = None, entity_id: str | int | None = None,
        data: Any = None,
    ) -> dict[str, Any]:
        if not isinstance(event_type, str) or not event_type.strip():
            raise ProtocolError("VALIDATION_ERROR", "event_type is required.")
        safe_data = sanitize_event_data(data if data is not None else {})
        try:
            encoded = json.dumps(safe_data, ensure_ascii=False, separators=(",", ":"))
        except (TypeError, ValueError) as exc:
            raise ProtocolError("VALIDATION_ERROR", "Event data must be JSON serializable.") from exc
        conn = get_connection(self.db_path)
        try:
            cursor = conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?,?,?,?,?)""",
                (actor_user_id, event_type.strip(), entity_type,
                 str(entity_id) if entity_id is not None else None, encoded),
            )
            conn.commit()
            row = conn.execute(
                """SELECT event_id,actor_user_id,event_type,entity_type,entity_id,
                          event_data_json,created_at FROM event_logs WHERE event_id=?""",
                (cursor.lastrowid,),
            ).fetchone()
            return self._parse_row(row)
        finally:
            conn.close()

    def list_events(self, admin_user_id: int, event_type: str | None = None,
                    limit: int = 50) -> list[dict[str, Any]]:
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 100:
            raise ProtocolError("VALIDATION_ERROR", "limit must be between 1 and 100.")
        if event_type is not None and (not isinstance(event_type, str) or not event_type.strip()):
            raise ProtocolError("VALIDATION_ERROR", "event_type cannot be empty.")
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)
            sql = """SELECT event_id,actor_user_id,event_type,entity_type,entity_id,
                            event_data_json,created_at FROM event_logs"""
            params: list[Any] = []
            if event_type is not None:
                sql += " WHERE event_type=?"
                params.append(event_type.strip())
            sql += " ORDER BY event_id DESC LIMIT ?"
            params.append(limit)
            return [self._parse_row(row) for row in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()
