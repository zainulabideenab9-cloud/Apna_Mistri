"""Worker availability updates and live availability events."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError
from app.protocol.events import EventBroadcaster, availability_changed_event


class AvailabilityService:
    """Read and update approved workers' availability."""

    def __init__(self, db_path: str | Path | None = None,
                 broadcaster: EventBroadcaster | None = None) -> None:
        self.db_path = db_path or DB_PATH
        self.broadcaster = broadcaster

    def set_availability(self, worker_user_id: int, availability: str) -> dict[str, Any]:
        if isinstance(worker_user_id, bool) or not isinstance(worker_user_id, int) or worker_user_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "worker_user_id must be a positive integer.")
        if availability not in ("Available", "Busy"):
            raise ProtocolError("VALIDATION_ERROR", "availability must be Available or Busy.")
        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            worker = conn.execute(
                """SELECT wp.verification_status FROM worker_profiles wp
                   JOIN users u ON u.user_id=wp.user_id
                   WHERE wp.user_id=? AND u.role='worker' AND u.is_active=1""",
                (worker_user_id,),
            ).fetchone()
            if worker is None or worker["verification_status"] != "Approved":
                raise ProtocolError("WORKER_NOT_FOUND", "Approved worker was not found.", status=404)
            if availability == "Available":
                active = conn.execute(
                    """SELECT 1 FROM bookings WHERE worker_user_id=?
                       AND status IN ('Accepted','InProgress') LIMIT 1""",
                    (worker_user_id,),
                ).fetchone()
                if active:
                    raise ProtocolError("ACTIVE_BOOKING_EXISTS", "Cannot become available with an active booking.", status=409)
            conn.execute("UPDATE worker_profiles SET availability=? WHERE user_id=?",
                         (availability, worker_user_id))
            import json
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'availability.changed','worker',?, ?)""",
                (worker_user_id, str(worker_user_id),
                 json.dumps({"availability": availability, "reason": "worker.updated"})),
            )
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        event = availability_changed_event(worker_user_id, availability, "worker.updated")
        if self.broadcaster is not None:
            self.broadcaster.publish(event)
        return {"worker_user_id": worker_user_id, "availability": availability}

    def get_availability(self, worker_user_id: int) -> dict[str, Any]:
        if isinstance(worker_user_id, bool) or not isinstance(worker_user_id, int) or worker_user_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "worker_user_id must be a positive integer.")
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                """SELECT wp.availability FROM worker_profiles wp
                   JOIN users u ON u.user_id=wp.user_id
                   WHERE wp.user_id=? AND u.role='worker'""",
                (worker_user_id,),
            ).fetchone()
            if row is None:
                raise ProtocolError("WORKER_NOT_FOUND", "Worker was not found.", status=404)
            return {"worker_user_id": worker_user_id, "availability": row["availability"]}
        finally:
            conn.close()
