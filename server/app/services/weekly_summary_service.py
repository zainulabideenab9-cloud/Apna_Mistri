"""Administrator weekly operational summaries using half-open UTC date windows."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError


class WeeklySummaryService:
    """Aggregate weekly operational counts from authoritative database rows."""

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

    def weekly_summary(self, admin_user_id: int,
                       week_start: str | None = None) -> dict[str, Any]:
        if week_start is None:
            today = datetime.now(timezone.utc).date()
            start = today - timedelta(days=today.weekday())
        else:
            if not isinstance(week_start, str):
                raise ProtocolError("VALIDATION_ERROR", "week_start must be an ISO date.")
            try:
                start = date.fromisoformat(week_start)
            except ValueError as exc:
                raise ProtocolError("VALIDATION_ERROR", "week_start must be an ISO date.") from exc
            if start.isoformat() != week_start:
                raise ProtocolError("VALIDATION_ERROR", "week_start must use YYYY-MM-DD.")
        end = start + timedelta(days=7)
        start_text, end_text = start.isoformat(), end.isoformat()
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)

            def count(sql: str, params: tuple[Any, ...] = ()) -> int:
                return int(conn.execute(sql, params).fetchone()[0])

            event_rows = conn.execute(
                """SELECT event_type, COUNT(*) AS count FROM event_logs
                   WHERE created_at >= ? AND created_at < ?
                   GROUP BY event_type ORDER BY event_type""",
                (start_text, end_text),
            ).fetchall()
            events_by_type = {row["event_type"]: int(row["count"]) for row in event_rows}
            return {
                "week_start": start_text,
                "week_end_exclusive": end_text,
                "new_users": count(
                    "SELECT COUNT(*) FROM users WHERE created_at>=? AND created_at<?",
                    (start_text, end_text),
                ),
                "new_workers": count(
                    """SELECT COUNT(*) FROM worker_profiles
                       WHERE created_at>=? AND created_at<?""",
                    (start_text, end_text),
                ),
                "bookings_created": count(
                    "SELECT COUNT(*) FROM bookings WHERE created_at>=? AND created_at<?",
                    (start_text, end_text),
                ),
                "bookings_completed": count(
                    """SELECT COUNT(*) FROM bookings WHERE status='Completed'
                       AND updated_at>=? AND updated_at<?""",
                    (start_text, end_text),
                ),
                "bookings_cancelled": count(
                    """SELECT COUNT(*) FROM bookings WHERE status='Cancelled'
                       AND updated_at>=? AND updated_at<?""",
                    (start_text, end_text),
                ),
                "ratings_created": count(
                    "SELECT COUNT(*) FROM ratings WHERE created_at>=? AND created_at<?",
                    (start_text, end_text),
                ),
                "complaints_created": count(
                    "SELECT COUNT(*) FROM complaints WHERE created_at>=? AND created_at<?",
                    (start_text, end_text),
                ),
                "complaints_resolved": count(
                    """SELECT COUNT(*) FROM complaints
                       WHERE resolved_at>=? AND resolved_at<?""",
                    (start_text, end_text),
                ),
                "subscriptions_created": count(
                    "SELECT COUNT(*) FROM subscriptions WHERE created_at>=? AND created_at<?",
                    (start_text, end_text),
                ),
                "events_by_type": events_by_type,
            }
        finally:
            conn.close()
