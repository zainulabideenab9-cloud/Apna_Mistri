"""Customer ratings for completed bookings."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError
from app.services.trust_service import TrustService


class RatingService:
    """Create and retrieve customer ratings without exposing private user data."""

    def __init__(self, db_path: str | Path | None = None,
                 trust_service: Any | None = None) -> None:
        self.db_path = db_path or DB_PATH
        self.trust_service = trust_service or TrustService(self.db_path)

    @staticmethod
    def _rating(row: Any) -> dict[str, Any]:
        return {key: row[key] for key in (
            "rating_id", "booking_id", "customer_user_id", "worker_user_id",
            "rating", "review", "created_at",
        )}

    def rate_booking(self, customer_user_id: int, booking_id: int,
                     rating: int, review: str | None = None) -> dict[str, Any]:
        if isinstance(customer_user_id, bool) or not isinstance(customer_user_id, int) or customer_user_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "customer_user_id must be a positive integer.")
        if isinstance(booking_id, bool) or not isinstance(booking_id, int) or booking_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "booking_id must be a positive integer.")
        if isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
            raise ProtocolError("VALIDATION_ERROR", "rating must be an integer from 1 to 5.")
        if review is not None and (not isinstance(review, str) or len(review) > 1000):
            raise ProtocolError("VALIDATION_ERROR", "review must be at most 1000 characters.")
        conn = get_connection(self.db_path)
        try:
            booking = conn.execute(
                "SELECT customer_user_id, worker_user_id, status FROM bookings WHERE booking_id=?",
                (booking_id,),
            ).fetchone()
            if booking is None or booking["customer_user_id"] != customer_user_id:
                raise ProtocolError("BOOKING_NOT_FOUND", "Booking was not found.", status=404)
            if booking["status"] != "Completed":
                raise ProtocolError("BOOKING_NOT_COMPLETED", "Only completed bookings can be rated.", status=409)
            try:
                cursor = conn.execute(
                    """INSERT INTO ratings
                       (booking_id, customer_user_id, worker_user_id, rating, review)
                       VALUES (?, ?, ?, ?, ?)""",
                    (booking_id, customer_user_id, booking["worker_user_id"], rating, review),
                )
            except Exception as exc:
                if "UNIQUE" in str(exc).upper():
                    raise ProtocolError("RATING_ALREADY_EXISTS", "This booking has already been rated.", status=409) from exc
                raise
            conn.commit()
            row = conn.execute(
                """SELECT rating_id, booking_id, customer_user_id, worker_user_id,
                          rating, review, created_at
                   FROM ratings WHERE rating_id=?""",
                (cursor.lastrowid,),
            ).fetchone()
            result = self._rating(row)
        finally:
            conn.close()
        trust = self.trust_service.recompute(booking["worker_user_id"])
        result["trust_score"] = trust["trust_score"]
        conn = get_connection(self.db_path)
        try:
            import json
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id,event_type,entity_type,entity_id,event_data_json)
                   VALUES (?, 'rating.created','rating',?, ?)""",
                (customer_user_id, str(result["rating_id"]),
                 json.dumps({"booking_id": booking_id, "rating": rating})),
            )
            conn.commit()
        finally:
            conn.close()
        return result

    def get_rating(self, customer_user_id: int, booking_id: int) -> dict[str, Any]:
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                """SELECT r.rating_id, r.booking_id, r.customer_user_id,
                          r.worker_user_id, r.rating, r.review, r.created_at
                   FROM ratings r JOIN bookings b ON b.booking_id=r.booking_id
                   WHERE r.booking_id=? AND b.customer_user_id=?""",
                (booking_id, customer_user_id),
            ).fetchone()
            if row is None:
                raise ProtocolError("RATING_NOT_FOUND", "Rating was not found.", status=404)
            return self._rating(row)
        finally:
            conn.close()
