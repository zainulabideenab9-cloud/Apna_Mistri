"""Transactional booking lifecycle operations."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.config import DB_PATH
from app.database.connection import get_connection
from app.matching.area_graph import load_area_graph
from app.protocol.errors import ProtocolError
from app.protocol.events import (
    EventBroadcaster, availability_changed_event, booking_event,
)
from app.services.pricing_service import PricingService
from app.services.trust_service import TrustService


_BOOKING_FIELDS = (
    "booking_id", "customer_user_id", "worker_user_id", "category_id",
    "area_id", "job_description", "estimated_min_pkr", "estimated_max_pkr",
    "status", "created_at", "updated_at",
)


def _positive_id(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ProtocolError("VALIDATION_ERROR", f"{field} must be a positive integer.")
    return value


def _booking_dict(row: Any) -> dict[str, Any]:
    return {field: row[field] for field in _BOOKING_FIELDS}


def _log_event(conn: Any, actor: int | None, event_type: str, booking_id: int,
               data: dict[str, Any] | None = None) -> None:
    import json
    conn.execute(
        """INSERT INTO event_logs
           (actor_user_id, event_type, entity_type, entity_id, event_data_json)
           VALUES (?, ?, 'booking', ?, ?)""",
        (actor, event_type, str(booking_id), json.dumps(data or {}, separators=(",", ":"))),
    )


class BookingService:
    """Create, authorize and transition customer-worker bookings."""

    def __init__(
        self,
        db_path: str | Path | None = None,
        pricing_service: Any | None = None,
        trust_service: Any | None = None,
        broadcaster: EventBroadcaster | None = None,
    ) -> None:
        self.db_path = db_path or DB_PATH
        self.pricing_service = pricing_service or PricingService(self.db_path)
        self.trust_service = trust_service or TrustService(self.db_path)
        self.broadcaster = broadcaster

    def _get(self, conn: Any, booking_id: int) -> dict[str, Any] | None:
        row = conn.execute(
            f"SELECT {', '.join(_BOOKING_FIELDS)} FROM bookings WHERE booking_id=?",
            (booking_id,),
        ).fetchone()
        return _booking_dict(row) if row else None

    def create_booking(
        self, customer_user_id: int, worker_user_id: int, category_id: str,
        area_id: str, job_description: str | None = None,
    ) -> dict[str, Any]:
        customer_user_id = _positive_id(customer_user_id, "customer_user_id")
        worker_user_id = _positive_id(worker_user_id, "worker_user_id")
        if not isinstance(category_id, str) or not category_id.strip():
            raise ProtocolError("VALIDATION_ERROR", "category_id is required.")
        if not isinstance(area_id, str) or not area_id.strip():
            raise ProtocolError("VALIDATION_ERROR", "area_id is required.")
        if job_description is not None and (
            not isinstance(job_description, str) or len(job_description) > 1000
        ):
            raise ProtocolError("VALIDATION_ERROR", "job_description must be at most 1000 characters.")
        graph = load_area_graph(self.db_path)
        allowed_areas = graph.search_area_ids(area_id)
        estimate: dict[str, Any] | None = None
        try:
            estimate = self.pricing_service.estimate(category_id, area_id) if self.pricing_service else None
        except ProtocolError as exc:
            if exc.code != "MODEL_NOT_AVAILABLE":
                raise
        conn = get_connection(self.db_path)
        try:
            customer = conn.execute(
                "SELECT 1 FROM users WHERE user_id=? AND role='customer' AND is_active=1",
                (customer_user_id,),
            ).fetchone()
            if customer is None:
                raise ProtocolError("CUSTOMER_NOT_FOUND", "Active customer was not found.", status=404)
            worker = conn.execute(
                """SELECT wp.area_id FROM worker_profiles wp
                   JOIN users u ON u.user_id=wp.user_id
                   WHERE wp.user_id=? AND u.role='worker' AND u.is_active=1
                     AND wp.verification_status='Approved'
                     AND wp.availability='Available'
                     AND wp.service_category_id=?""",
                (worker_user_id, category_id),
            ).fetchone()
            if worker is None or worker["area_id"] not in allowed_areas:
                raise ProtocolError("WORKER_NOT_AVAILABLE", "Worker is not eligible for this booking.", status=409)
            active = conn.execute(
                """SELECT 1 FROM bookings WHERE worker_user_id=?
                   AND status IN ('Accepted','InProgress') LIMIT 1""",
                (worker_user_id,),
            ).fetchone()
            if active:
                raise ProtocolError("WORKER_BUSY", "Worker already has an active booking.", status=409)
            minimum = estimate.get("estimated_min_pkr") if estimate else None
            maximum = estimate.get("estimated_max_pkr") if estimate else None
            cursor = conn.execute(
                """INSERT INTO bookings
                   (customer_user_id, worker_user_id, category_id, area_id,
                    job_description, estimated_min_pkr, estimated_max_pkr, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, 'Pending')""",
                (customer_user_id, worker_user_id, category_id, area_id,
                 job_description, minimum, maximum),
            )
            booking_id = int(cursor.lastrowid)
            _log_event(conn, customer_user_id, "booking.created", booking_id)
            conn.commit()
            return self._get_after_commit(booking_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _get_after_commit(self, booking_id: int) -> dict[str, Any]:
        conn = get_connection(self.db_path)
        try:
            result = self._get(conn, booking_id)
            if result is None:
                raise ProtocolError("BOOKING_NOT_FOUND", "Booking was not found.", status=404)
            return result
        finally:
            conn.close()

    def get_booking(self, booking_id: int, actor_user_id: int, actor_role: str) -> dict[str, Any]:
        booking_id = _positive_id(booking_id, "booking_id")
        actor_user_id = _positive_id(actor_user_id, "actor_user_id")
        conn = get_connection(self.db_path)
        try:
            row = self._get(conn, booking_id)
            if row is None:
                raise ProtocolError("BOOKING_NOT_FOUND", "Booking was not found.", status=404)
            allowed = (
                actor_role == "administrator"
                or (actor_role == "customer" and row["customer_user_id"] == actor_user_id)
                or (actor_role == "worker" and row["worker_user_id"] == actor_user_id)
            )
            if not allowed:
                raise ProtocolError("BOOKING_NOT_FOUND", "Booking was not found.", status=404)
            return row
        finally:
            conn.close()

    def list_customer_bookings(self, customer_user_id: int) -> list[dict[str, Any]]:
        customer_user_id = _positive_id(customer_user_id, "customer_user_id")
        conn = get_connection(self.db_path)
        try:
            rows = conn.execute(
                f"SELECT {', '.join(_BOOKING_FIELDS)} FROM bookings WHERE customer_user_id=? ORDER BY booking_id DESC",
                (customer_user_id,),
            ).fetchall()
            return [_booking_dict(row) for row in rows]
        finally:
            conn.close()

    def list_worker_bookings(self, worker_user_id: int, status: str | None = None) -> list[dict[str, Any]]:
        worker_user_id = _positive_id(worker_user_id, "worker_user_id")
        if status is not None and status not in {
            "Pending", "Accepted", "Declined", "InProgress", "Completed", "Cancelled"
        }:
            raise ProtocolError("VALIDATION_ERROR", "Invalid booking status.")
        conn = get_connection(self.db_path)
        try:
            sql = f"SELECT {', '.join(_BOOKING_FIELDS)} FROM bookings WHERE worker_user_id=?"
            params: list[Any] = [worker_user_id]
            if status is not None:
                sql += " AND status=?"
                params.append(status)
            sql += " ORDER BY booking_id DESC"
            return [_booking_dict(row) for row in conn.execute(sql, params).fetchall()]
        finally:
            conn.close()

    def accept_booking(self, worker_user_id: int, booking_id: int) -> dict[str, Any]:
        worker_user_id = _positive_id(worker_user_id, "worker_user_id")
        booking_id = _positive_id(booking_id, "booking_id")
        conn = get_connection(self.db_path)
        availability_event = None
        try:
            conn.execute("BEGIN IMMEDIATE")
            booking = self._get(conn, booking_id)
            if booking is None or booking["worker_user_id"] != worker_user_id:
                raise ProtocolError("BOOKING_NOT_FOUND", "Booking was not found.", status=404)
            if booking["status"] != "Pending":
                raise ProtocolError("INVALID_BOOKING_STATE", "Only pending bookings can be accepted.", status=409)
            worker = conn.execute(
                """SELECT wp.verification_status FROM worker_profiles wp
                   JOIN users u ON u.user_id=wp.user_id
                   WHERE wp.user_id=? AND u.is_active=1 AND u.role='worker'""",
                (worker_user_id,),
            ).fetchone()
            if worker is None or worker["verification_status"] != "Approved":
                raise ProtocolError("WORKER_NOT_APPROVED", "Worker is not approved.", status=409)
            active = conn.execute(
                """SELECT 1 FROM bookings WHERE worker_user_id=?
                   AND booking_id<>? AND status IN ('Accepted','InProgress') LIMIT 1""",
                (worker_user_id, booking_id),
            ).fetchone()
            if active:
                raise ProtocolError("ACTIVE_BOOKING_EXISTS", "Worker already has an active booking.", status=409)
            conn.execute(
                "UPDATE bookings SET status='Accepted', updated_at=CURRENT_TIMESTAMP WHERE booking_id=?",
                (booking_id,),
            )
            conn.execute("UPDATE worker_profiles SET availability='Busy' WHERE user_id=?", (worker_user_id,))
            _log_event(conn, worker_user_id, "booking.accepted", booking_id)
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'availability.changed','worker',?, ?)""",
                (worker_user_id, str(worker_user_id), '{"availability":"Busy","reason":"booking.accepted"}'),
            )
            conn.commit()
            updated = self._get_after_commit(booking_id)
            availability_event = availability_changed_event(worker_user_id, "Busy", "booking.accepted")
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._publish(availability_event)
        self._publish(booking_event("booking.accepted", updated))
        return updated

    def decline_booking(self, worker_user_id: int, booking_id: int) -> dict[str, Any]:
        return self._simple_transition(worker_user_id, booking_id, "Pending", "Declined", "booking.declined")

    def start_booking(self, worker_user_id: int, booking_id: int) -> dict[str, Any]:
        return self._simple_transition(worker_user_id, booking_id, "Accepted", "InProgress", "booking.started")

    def _simple_transition(self, worker_user_id: int, booking_id: int, expected: str,
                           new_status: str, event_name: str) -> dict[str, Any]:
        worker_user_id = _positive_id(worker_user_id, "worker_user_id")
        booking_id = _positive_id(booking_id, "booking_id")
        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            booking = self._get(conn, booking_id)
            if booking is None or booking["worker_user_id"] != worker_user_id:
                raise ProtocolError("BOOKING_NOT_FOUND", "Booking was not found.", status=404)
            if booking["status"] != expected:
                raise ProtocolError("INVALID_BOOKING_STATE", f"Booking must be {expected}.", status=409)
            conn.execute("UPDATE bookings SET status=?, updated_at=CURRENT_TIMESTAMP WHERE booking_id=?",
                         (new_status, booking_id))
            _log_event(conn, worker_user_id, event_name, booking_id)
            conn.commit()
            updated = self._get_after_commit(booking_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        self._publish(booking_event(event_name, updated))
        return updated

    def cancel_booking(self, customer_user_id: int, booking_id: int) -> dict[str, Any]:
        customer_user_id = _positive_id(customer_user_id, "customer_user_id")
        booking_id = _positive_id(booking_id, "booking_id")
        released = False
        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            booking = self._get(conn, booking_id)
            if booking is None or booking["customer_user_id"] != customer_user_id:
                raise ProtocolError("BOOKING_NOT_FOUND", "Booking was not found.", status=404)
            if booking["status"] not in ("Pending", "Accepted"):
                raise ProtocolError("INVALID_BOOKING_STATE", "This booking cannot be cancelled.", status=409)
            was_accepted = booking["status"] == "Accepted"
            conn.execute("UPDATE bookings SET status='Cancelled', updated_at=CURRENT_TIMESTAMP WHERE booking_id=?",
                         (booking_id,))
            _log_event(conn, customer_user_id, "booking.cancelled", booking_id)
            if was_accepted:
                active = conn.execute(
                    """SELECT 1 FROM bookings WHERE worker_user_id=?
                       AND status IN ('Accepted','InProgress') LIMIT 1""",
                    (booking["worker_user_id"],),
                ).fetchone()
                if active is None:
                    conn.execute("UPDATE worker_profiles SET availability='Available' WHERE user_id=?",
                                 (booking["worker_user_id"],))
                    released = True
                    conn.execute(
                        """INSERT INTO event_logs
                           (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                           VALUES (?, 'availability.changed','worker',?, ?)""",
                        (customer_user_id, str(booking["worker_user_id"]),
                         '{"availability":"Available","reason":"booking.cancelled"}'),
                    )
            conn.commit()
            updated = self._get_after_commit(booking_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        if released:
            self._publish(availability_changed_event(
                updated["worker_user_id"], "Available", "booking.cancelled"
            ))
        self._publish(booking_event("booking.cancelled", updated))
        return updated

    def complete_booking(self, worker_user_id: int, booking_id: int) -> dict[str, Any]:
        worker_user_id = _positive_id(worker_user_id, "worker_user_id")
        booking_id = _positive_id(booking_id, "booking_id")
        conn = get_connection(self.db_path)
        try:
            conn.execute("BEGIN IMMEDIATE")
            booking = self._get(conn, booking_id)
            if booking is None or booking["worker_user_id"] != worker_user_id:
                raise ProtocolError("BOOKING_NOT_FOUND", "Booking was not found.", status=404)
            if booking["status"] != "InProgress":
                raise ProtocolError("INVALID_BOOKING_STATE", "Only in-progress bookings can be completed.", status=409)
            conn.execute("UPDATE bookings SET status='Completed', updated_at=CURRENT_TIMESTAMP WHERE booking_id=?",
                         (booking_id,))
            conn.execute("UPDATE worker_profiles SET availability='Available' WHERE user_id=?",
                         (worker_user_id,))
            _log_event(conn, worker_user_id, "booking.completed", booking_id)
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'availability.changed','worker',?, ?)""",
                (worker_user_id, str(worker_user_id), '{"availability":"Available","reason":"booking.completed"}'),
            )
            conn.commit()
            updated = self._get_after_commit(booking_id)
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        trust_result = self.trust_service.recompute(worker_user_id) if self.trust_service else {}
        updated["trust_score"] = trust_result.get("trust_score") if isinstance(trust_result, dict) else trust_result
        self._publish(availability_changed_event(worker_user_id, "Available", "booking.completed"))
        self._publish(booking_event("booking.completed", updated))
        return updated

    def _publish(self, event: dict[str, Any] | None) -> None:
        if event is not None and self.broadcaster is not None:
            self.broadcaster.publish(event)
