"""Administrator-managed worker subscription records."""
from __future__ import annotations

from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError


_SUBSCRIPTION_FIELDS = (
    "subscription_id", "worker_user_id", "plan_name", "status",
    "starts_at", "expires_at", "created_at",
)
_VALID_STATUSES = ("Active", "Inactive", "Expired", "Cancelled")


def _subscription(row: Any) -> dict[str, Any]:
    return {field: row[field] for field in _SUBSCRIPTION_FIELDS}


def _validate_iso(value: str | None, field: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ProtocolError("VALIDATION_ERROR", f"{field} must be an ISO date or datetime.")
    try:
        # Accept ISO date or datetime; normalize validation only, preserve supplied text.
        if "T" in value or " " in value:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        else:
            date.fromisoformat(value)
    except ValueError as exc:
        raise ProtocolError("VALIDATION_ERROR", f"{field} must be an ISO date or datetime.") from exc
    return value


class SubscriptionService:
    """Create, update and scope subscription records."""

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

    def create_subscription(
        self, admin_user_id: int, worker_user_id: int, plan_name: str,
        starts_at: str | None = None, expires_at: str | None = None,
        status: str = "Active",
    ) -> dict[str, Any]:
        if isinstance(worker_user_id, bool) or not isinstance(worker_user_id, int) or worker_user_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "worker_user_id must be a positive integer.")
        if not isinstance(plan_name, str) or not plan_name.strip() or len(plan_name.strip()) > 50:
            raise ProtocolError("VALIDATION_ERROR", "plan_name is required and must be at most 50 characters.")
        if status not in _VALID_STATUSES:
            raise ProtocolError("VALIDATION_ERROR", "Invalid subscription status.")
        starts_at = _validate_iso(starts_at, "starts_at")
        expires_at = _validate_iso(expires_at, "expires_at")
        if starts_at and expires_at:
            try:
                start_dt = datetime.fromisoformat(starts_at.replace("Z", "+00:00")) if ("T" in starts_at or " " in starts_at) else datetime.combine(date.fromisoformat(starts_at), datetime.min.time())
                end_dt = datetime.fromisoformat(expires_at.replace("Z", "+00:00")) if ("T" in expires_at or " " in expires_at) else datetime.combine(date.fromisoformat(expires_at), datetime.min.time())
                # Compare timezone-aware and naive values consistently as UTC.
                if start_dt.tzinfo is None:
                    start_dt = start_dt.replace(tzinfo=timezone.utc)
                if end_dt.tzinfo is None:
                    end_dt = end_dt.replace(tzinfo=timezone.utc)
                if end_dt < start_dt:
                    raise ProtocolError("VALIDATION_ERROR", "expires_at must not precede starts_at.")
            except ValueError as exc:
                raise ProtocolError("VALIDATION_ERROR", "Invalid subscription date range.") from exc
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)
            worker = conn.execute(
                """SELECT 1 FROM users u JOIN worker_profiles wp ON wp.user_id=u.user_id
                   WHERE u.user_id=? AND u.role='worker'""",
                (worker_user_id,),
            ).fetchone()
            if worker is None:
                raise ProtocolError("WORKER_NOT_FOUND", "Worker was not found.", status=404)
            cursor = conn.execute(
                """INSERT INTO subscriptions
                   (worker_user_id,plan_name,status,starts_at,expires_at)
                   VALUES (?,?,?,?,?)""",
                (worker_user_id, plan_name.strip(), status, starts_at, expires_at),
            )
            subscription_id = int(cursor.lastrowid)
            import json
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'subscription.created','subscription',?, ?)""",
                (admin_user_id, str(subscription_id),
                 json.dumps({"worker_user_id": worker_user_id, "plan_name": plan_name.strip(), "status": status})),
            )
            conn.commit()
            row = conn.execute(
                f"SELECT {', '.join(_SUBSCRIPTION_FIELDS)} FROM subscriptions WHERE subscription_id=?",
                (subscription_id,),
            ).fetchone()
            return _subscription(row)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def update_subscription_status(self, admin_user_id: int, subscription_id: int,
                                   status: str) -> dict[str, Any]:
        if isinstance(subscription_id, bool) or not isinstance(subscription_id, int) or subscription_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "subscription_id must be a positive integer.")
        if status not in _VALID_STATUSES:
            raise ProtocolError("VALIDATION_ERROR", "Invalid subscription status.")
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)
            cursor = conn.execute(
                "UPDATE subscriptions SET status=? WHERE subscription_id=?",
                (status, subscription_id),
            )
            if cursor.rowcount == 0:
                raise ProtocolError("SUBSCRIPTION_NOT_FOUND", "Subscription was not found.", status=404)
            import json
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'subscription.updated','subscription',?, ?)""",
                (admin_user_id, str(subscription_id), json.dumps({"status": status})),
            )
            conn.commit()
            return _subscription(conn.execute(
                f"SELECT {', '.join(_SUBSCRIPTION_FIELDS)} FROM subscriptions WHERE subscription_id=?",
                (subscription_id,),
            ).fetchone())
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def list_admin_subscriptions(self, admin_user_id: int,
                                 status: str | None = None) -> list[dict[str, Any]]:
        if status is not None and status not in _VALID_STATUSES:
            raise ProtocolError("VALIDATION_ERROR", "Invalid subscription status.")
        conn = get_connection(self.db_path)
        try:
            self._require_admin(conn, admin_user_id)
            sql = f"SELECT {', '.join(_SUBSCRIPTION_FIELDS)} FROM subscriptions"
            params: tuple[Any, ...] = ()
            if status is not None:
                sql += " WHERE status=?"
                params = (status,)
            sql += " ORDER BY subscription_id DESC"
            return [_subscription(row) for row in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

    def list_worker_subscriptions(self, worker_user_id: int) -> list[dict[str, Any]]:
        if isinstance(worker_user_id, bool) or not isinstance(worker_user_id, int) or worker_user_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "worker_user_id must be a positive integer.")
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                f"""SELECT {', '.join(_SUBSCRIPTION_FIELDS)} FROM subscriptions
                    WHERE worker_user_id=? ORDER BY subscription_id DESC""",
                (worker_user_id,),
            ).fetchall()
            return [_subscription(row) for row in rows]
        finally:
            conn.close()

    def get_active_subscription(self, worker_user_id: int) -> dict[str, Any] | None:
        if isinstance(worker_user_id, bool) or not isinstance(worker_user_id, int) or worker_user_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "worker_user_id must be a positive integer.")
        today = datetime.now(timezone.utc).date().isoformat()
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                f"""SELECT {', '.join(_SUBSCRIPTION_FIELDS)} FROM subscriptions
                    WHERE worker_user_id=? AND status='Active'
                      AND (expires_at IS NULL OR substr(expires_at,1,10)>=?)
                    ORDER BY subscription_id DESC LIMIT 1""",
                (worker_user_id, today),
            ).fetchone()
            return _subscription(row) if row else None
        finally:
            conn.close()
