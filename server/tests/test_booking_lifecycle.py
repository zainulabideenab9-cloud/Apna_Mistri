"""Booking lifecycle integration tests against the repository's real seed data."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.errors import ProtocolError
from app.protocol.events import EventBroadcaster
from app.services.booking_service import BookingService


class StubPricing:
    """Deterministic pricing dependency for lifecycle tests."""

    def estimate(self, category_id, area_id):
        return {
            "category_id": category_id, "area_id": area_id,
            "estimated_min_pkr": 1000, "estimated_max_pkr": 1500,
        }


def _user(conn, name, role, index):
    cursor = conn.execute(
        "INSERT INTO users (name, phone, password_hash, role, is_active) VALUES (?, ?, ?, ?, 1)",
        (name, f"030{index:08d}", "test-hash", role),
    )
    return int(cursor.lastrowid)


@pytest.fixture
def setup_db(tmp_path):
    source = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(source / filename, seed_dir / filename)
    db_path = tmp_path / "bookings.sqlite3"
    initialize_schema(db_path)
    seed_database(db_path, seed_dir)
    conn = get_connection(db_path)
    try:
        customer = _user(conn, "Customer", "customer", 1)
        other_customer = _user(conn, "Other customer", "customer", 2)
        worker = _user(conn, "Worker", "worker", 3)
        pending_worker = _user(conn, "Pending worker", "worker", 4)
        category = conn.execute(
            "SELECT category_id FROM job_categories WHERE is_active=1 ORDER BY category_id LIMIT 1"
        ).fetchone()[0]
        area = conn.execute(
            "SELECT area_id FROM areas WHERE is_active=1 ORDER BY area_id LIMIT 1"
        ).fetchone()[0]
        conn.execute(
            """INSERT INTO worker_profiles
               (user_id, cnic, service_category_id, area_id, experience,
                verification_status, availability)
               VALUES (?, '3520212345671', ?, ?, 3, 'Approved', 'Available')""",
            (worker, category, area),
        )
        conn.execute(
            """INSERT INTO worker_profiles
               (user_id, cnic, service_category_id, area_id, experience,
                verification_status, availability)
               VALUES (?, '3520212345672', ?, ?, 1, 'Pending', 'Available')""",
            (pending_worker, category, area),
        )
        conn.commit()
    finally:
        conn.close()
    return db_path, customer, other_customer, worker, pending_worker, category, area


@pytest.fixture
def service(setup_db):
    db_path, *_ = setup_db
    return BookingService(db_path, pricing_service=StubPricing())


def _create(service, ids, customer=None, worker=None):
    _db, default_customer, _other, default_worker, _pending, category, area = ids
    return service.create_booking(
        customer or default_customer, worker or default_worker, category, area, "Repair kitchen tap"
    )


def test_create_pending_with_estimate_and_safe_fields(setup_db):
    service = BookingService(setup_db[0], pricing_service=StubPricing())
    booking = _create(service, setup_db)
    assert booking["status"] == "Pending"
    assert booking["estimated_min_pkr"] == 1000
    assert booking["estimated_max_pkr"] == 1500
    assert not ({"cnic", "phone", "password_hash"} & set(booking))


def test_unapproved_or_busy_worker_cannot_be_booked(setup_db):
    db_path, customer, _other, worker, pending_worker, category, area = setup_db
    service = BookingService(db_path, pricing_service=StubPricing())
    with pytest.raises(ProtocolError):
        service.create_booking(customer, pending_worker, category, area)
    conn = get_connection(db_path)
    try:
        conn.execute("UPDATE worker_profiles SET availability='Busy' WHERE user_id=?", (worker,))
        conn.commit()
    finally:
        conn.close()
    with pytest.raises(ProtocolError):
        service.create_booking(customer, worker, category, area)


def test_accept_sets_busy_and_blocks_second_active_booking(setup_db):
    service = BookingService(setup_db[0], pricing_service=StubPricing())
    first = _create(service, setup_db)
    second = _create(service, setup_db)
    accepted = service.accept_booking(setup_db[3], first["booking_id"])
    assert accepted["status"] == "Accepted"
    conn = get_connection(setup_db[0])
    try:
        assert conn.execute(
            "SELECT availability FROM worker_profiles WHERE user_id=?", (setup_db[3],)
        ).fetchone()[0] == "Busy"
    finally:
        conn.close()
    with pytest.raises(ProtocolError):
        service.accept_booking(setup_db[3], second["booking_id"])


def test_decline_start_complete_and_release_availability(setup_db):
    service = BookingService(setup_db[0], pricing_service=StubPricing())
    decline = _create(service, setup_db)
    assert service.decline_booking(setup_db[3], decline["booking_id"])["status"] == "Declined"
    active = _create(service, setup_db)
    service.accept_booking(setup_db[3], active["booking_id"])
    assert service.start_booking(setup_db[3], active["booking_id"])["status"] == "InProgress"
    completed = service.complete_booking(setup_db[3], active["booking_id"])
    assert completed["status"] == "Completed"
    conn = get_connection(setup_db[0])
    try:
        assert conn.execute(
            "SELECT availability FROM worker_profiles WHERE user_id=?", (setup_db[3],)
        ).fetchone()[0] == "Available"
    finally:
        conn.close()


def test_customer_cancel_pending_and_unauthorized_get(setup_db):
    service = BookingService(setup_db[0], pricing_service=StubPricing())
    booking = _create(service, setup_db)
    assert service.cancel_booking(setup_db[1], booking["booking_id"])["status"] == "Cancelled"
    with pytest.raises(ProtocolError) as error:
        service.get_booking(booking["booking_id"], setup_db[2], "customer")
    assert error.value.code == "BOOKING_NOT_FOUND"
