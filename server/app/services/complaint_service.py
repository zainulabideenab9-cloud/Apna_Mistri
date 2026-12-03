"""Customer complaints and administrator resolution workflow."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError
from app.services.trust_service import TrustService


_COMPLAINT_FIELDS = (
    "complaint_id", "booking_id", "customer_user_id", "worker_user_id",
    "description", "status", "decision", "resolution_note", "resolved_by",
    "created_at", "resolved_at",
)


def _complaint(row: Any) -> dict[str, Any]:
    return {key: row[key] for key in _COMPLAINT_FIELDS}


class ComplaintService:
    """Create customer-scoped complaints and resolve them as an administrator."""

    def __init__(self, db_path: str | Path | None = None,
                 trust_service: Any | None = None) -> None:
        self.db_path = db_path or DB_PATH
        self.trust_service = trust_service or TrustService(self.db_path)

    def create_complaint(self, customer_user_id: int, booking_id: int,
                         description: str) -> dict[str, Any]:
        if isinstance(customer_user_id, bool) or not isinstance(customer_user_id, int) or customer_user_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "customer_user_id must be a positive integer.")
        if isinstance(booking_id, bool) or not isinstance(booking_id, int) or booking_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "booking_id must be a positive integer.")
        if not isinstance(description, str) or not 5 <= len(description.strip()) <= 2000:
            raise ProtocolError("VALIDATION_ERROR", "description must contain 5 to 2000 characters.")
        conn = get_connection(self.db_path)
        try:
            booking = conn.execute(
                """SELECT customer_user_id, worker_user_id, status
                   FROM bookings WHERE booking_id=?""", (booking_id,)
            ).fetchone()
            if booking is None or booking["customer_user_id"] != customer_user_id:
                raise ProtocolError("BOOKING_NOT_FOUND", "Booking was not found.", status=404)
            if booking["status"] not in ("Accepted", "InProgress", "Completed"):
                raise ProtocolError("INVALID_BOOKING_STATE", "A complaint requires an accepted or completed booking.", status=409)
            cursor = conn.execute(
                """INSERT INTO complaints
                   (booking_id, customer_user_id, worker_user_id, description, status, decision)
                   VALUES (?, ?, ?, ?, 'Open', NULL)""",
                (booking_id, customer_user_id, booking["worker_user_id"], description.strip()),
            )
            complaint_id = int(cursor.lastrowid)
            import json
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'complaint.created','complaint',?, ?)""",
                (customer_user_id, str(complaint_id), json.dumps({"booking_id": booking_id})),
            )
            conn.commit()
            row = conn.execute(
                f"SELECT {', '.join(_COMPLAINT_FIELDS)} FROM complaints WHERE complaint_id=?",
                (complaint_id,),
            ).fetchone()
            return _complaint(row)
        finally:
            conn.close()

    def list_customer_complaints(self, customer_user_id: int) -> list[dict[str, Any]]:
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                f"""SELECT {', '.join(_COMPLAINT_FIELDS)} FROM complaints
                    WHERE customer_user_id=? ORDER BY complaint_id DESC""",
                (customer_user_id,),
            ).fetchall()
            return [_complaint(row) for row in rows]
        finally:
            conn.close()

    def list_admin_complaints(self, status: str | None = None) -> list[dict[str, Any]]:
        if status is not None and status not in ("Open", "UnderReview", "Resolved"):
            raise ProtocolError("VALIDATION_ERROR", "Invalid complaint status.")
        conn = get_connection(self.db_path)
        try:
            sql = f"SELECT {', '.join(_COMPLAINT_FIELDS)} FROM complaints"
            params: tuple[Any, ...] = ()
            if status is not None:
                sql += " WHERE status=?"
                params = (status,)
            sql += " ORDER BY complaint_id DESC"
            return [_complaint(row) for row in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

    def resolve_complaint(self, admin_user_id: int, complaint_id: int,
                          decision: str, resolution_note: str | None = None) -> dict[str, Any]:
        if isinstance(admin_user_id, bool) or not isinstance(admin_user_id, int) or admin_user_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "admin_user_id must be a positive integer.")
        if isinstance(complaint_id, bool) or not isinstance(complaint_id, int) or complaint_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "complaint_id must be a positive integer.")
        if decision not in ("Upheld", "NotUpheld"):
            raise ProtocolError("VALIDATION_ERROR", "decision must be Upheld or NotUpheld.")
        if resolution_note is not None and (
            not isinstance(resolution_note, str) or len(resolution_note) > 2000
        ):
            raise ProtocolError("VALIDATION_ERROR", "resolution_note must be at most 2000 characters.")
        conn = get_connection(self.db_path)
        try:
            admin = conn.execute(
                "SELECT 1 FROM users WHERE user_id=? AND role='administrator' AND is_active=1",
                (admin_user_id,),
            ).fetchone()
            if admin is None:
                raise ProtocolError("FORBIDDEN", "An active administrator is required.", status=403)
            complaint = conn.execute(
                "SELECT worker_user_id, status FROM complaints WHERE complaint_id=?",
                (complaint_id,),
            ).fetchone()
            if complaint is None:
                raise ProtocolError("COMPLAINT_NOT_FOUND", "Complaint was not found.", status=404)
            if complaint["status"] == "Resolved":
                raise ProtocolError("COMPLAINT_ALREADY_RESOLVED", "Complaint is already resolved.", status=409)
            conn.execute(
                """UPDATE complaints SET status='Resolved', decision=?,
                   resolution_note=?, resolved_by=?, resolved_at=CURRENT_TIMESTAMP
                   WHERE complaint_id=?""",
                (decision, resolution_note, admin_user_id, complaint_id),
            )
            import json
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'complaint.resolved','complaint',?, ?)""",
                (admin_user_id, str(complaint_id),
                 json.dumps({"decision": decision}, separators=(",", ":"))),
            )
            conn.commit()
            row = conn.execute(
                f"SELECT {', '.join(_COMPLAINT_FIELDS)} FROM complaints WHERE complaint_id=?",
                (complaint_id,),
            ).fetchone()
            result = _complaint(row)
        finally:
            conn.close()
        if decision == "Upheld":
            trust = self.trust_service.recompute(complaint["worker_user_id"])
            result["trust_score"] = trust["trust_score"]
        return result
