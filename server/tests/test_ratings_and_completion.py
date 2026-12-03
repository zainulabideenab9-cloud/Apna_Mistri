"""Rating and completion authorization integration tests."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.errors import ProtocolError
from app.services.booking_service import BookingService
from app.services.rating_service import RatingService


class StubPricing:
    def estimate(self, category_id, area_id):
        return {"estimated_min_pkr": 700, "estimated_max_pkr": 1100}


@pytest.fixture
def db(tmp_path):
    source = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed = tmp_path / "seed"
    seed.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(source / filename, seed / filename)
    path = tmp_path / "ratings.sqlite3"
    initialize_schema(path)
    seed_database(path, seed)
    conn = get_connection(path)
    try:
        def user(name, role, n):
            return int(conn.execute(
                "INSERT INTO users (name,phone,password_hash,role,is_active) VALUES (?,?,? ,?,1)",
                (name, f"032{n:08d}", "hash", role),
            ).lastrowid)
        customer = user("Customer", "customer", 1)
        other_customer = user("Other", "customer", 2)
        worker = user("Worker", "worker", 3)
        other_worker = user("Other worker", "worker", 4)
        category = conn.execute("SELECT category_id FROM job_categories LIMIT 1").fetchone()[0]
        area = conn.execute("SELECT area_id FROM areas LIMIT 1").fetchone()[0]
        for uid, cnic in ((worker, "3520212345691"), (other_worker, "3520212345692")):
            conn.execute(
                """INSERT INTO worker_profiles
                   (user_id,cnic,service_category_id,area_id,experience,verification_status,availability)
                   VALUES (?,?, ?, ?, 2,'Approved','Available')""",
                (uid, cnic, category, area),
            )
        conn.commit()
    finally:
        conn.close()
    return path, customer, other_customer, worker, other_worker, category, area


def _booking(db, worker=None):
    path, customer, _other, default_worker, _other_worker, category, area = db
    return BookingService(path, StubPricing()).create_booking(
        customer, worker or default_worker, category, area
    )


def test_rating_requires_completion_and_customer_ownership(db):
    path, customer, other_customer, worker, _other_worker, *_ = db
    booking = _booking(db)
    ratings = RatingService(path)
    with pytest.raises(ProtocolError):
        ratings.rate_booking(customer, booking["booking_id"], 5)
    with pytest.raises(ProtocolError):
        ratings.rate_booking(other_customer, booking["booking_id"], 5)
    with pytest.raises(ProtocolError):
        ratings.rate_booking(customer, booking["booking_id"], 0)


def test_only_assigned_worker_can_complete(db):
    path, customer, _other, worker, other_worker, category, area = db
    booking = _booking(db)
    service = BookingService(path, StubPricing())
    service.accept_booking(worker, booking["booking_id"])
    with pytest.raises(ProtocolError):
        service.complete_booking(other_worker, booking["booking_id"])
    service.start_booking(worker, booking["booking_id"])
    assert service.complete_booking(worker, booking["booking_id"])["status"] == "Completed"


def test_completed_booking_rating_recomputes_trust_and_logs_event(db):
    path, customer, _other, worker, _other_worker, *_ = db
    booking = _booking(db)
    bookings = BookingService(path, StubPricing())
    bookings.accept_booking(worker, booking["booking_id"])
    bookings.start_booking(worker, booking["booking_id"])
    bookings.complete_booking(worker, booking["booking_id"])
    ratings = RatingService(path)
    result = ratings.rate_booking(customer, booking["booking_id"], 5, "Excellent work")
    assert result["trust_score"] == 74.5
    with pytest.raises(ProtocolError) as error:
        ratings.rate_booking(customer, booking["booking_id"], 5)
    assert error.value.code == "RATING_ALREADY_EXISTS"
    conn = get_connection(path)
    try:
        row = conn.execute(
            "SELECT event_type FROM event_logs WHERE event_type='rating.created'"
        ).fetchone()
        assert row is not None
        rating = conn.execute(
            "SELECT customer_user_id, worker_user_id, rating FROM ratings WHERE booking_id=?",
            (booking["booking_id"],),
        ).fetchone()
        assert rating["customer_user_id"] == customer
        assert rating["worker_user_id"] == worker
        assert rating["rating"] == 5
    finally:
        conn.close()
