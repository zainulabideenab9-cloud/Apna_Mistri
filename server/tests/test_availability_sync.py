"""Availability service and broadcaster synchronization tests."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.errors import ProtocolError
from app.protocol.events import EventBroadcaster
from app.services.availability_service import AvailabilityService
from app.services.booking_service import BookingService


class StubPricing:
    def estimate(self, category_id, area_id):
        return {"estimated_min_pkr": 500, "estimated_max_pkr": 900}


def _user(conn, name, role, n):
    return int(conn.execute(
        "INSERT INTO users (name, phone, password_hash, role, is_active) VALUES (?, ?, ?, ?, 1)",
        (name, f"031{n:08d}", "hash", role),
    ).lastrowid)


@pytest.fixture
def db(tmp_path):
    source = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed = tmp_path / "seed"
    seed.mkdir()
    for name in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(source / name, seed / name)
    path = tmp_path / "availability.sqlite3"
    initialize_schema(path)
    seed_database(path, seed)
    conn = get_connection(path)
    try:
        customer = _user(conn, "Customer", "customer", 1)
        worker = _user(conn, "Worker", "worker", 2)
        category = conn.execute("SELECT category_id FROM job_categories LIMIT 1").fetchone()[0]
        area = conn.execute("SELECT area_id FROM areas LIMIT 1").fetchone()[0]
        conn.execute(
            """INSERT INTO worker_profiles
               (user_id,cnic,service_category_id,area_id,experience,verification_status,availability)
               VALUES (?, '3520212345681', ?, ?, 2, 'Approved', 'Available')""",
            (worker, category, area),
        )
        conn.commit()
    finally:
        conn.close()
    return path, customer, worker, category, area


def test_broadcaster_subscribe_unsubscribe_and_failed_callback():
    broadcaster = EventBroadcaster()
    received = []
    unsubscribe = broadcaster.subscribe(received.append)
    assert broadcaster.publish({"event": "one"}) == 1
    assert len(received) == 1
    unsubscribe()
    assert broadcaster.publish({"event": "two"}) == 0
    def broken(_event):
        raise RuntimeError("gone")
    broadcaster.subscribe(broken)
    assert broadcaster.publish({"event": "three"}) == 0
    assert broadcaster.publish({"event": "four"}) == 0


def test_set_busy_broadcasts_and_active_booking_prevents_available(db):
    path, _customer, worker, _category, _area = db
    broadcaster = EventBroadcaster()
    received = []
    broadcaster.subscribe(received.append)
    availability = AvailabilityService(path, broadcaster)
    assert availability.set_availability(worker, "Busy")["availability"] == "Busy"
    assert received[-1]["event"] == "availability.changed"
    # Restore Available before booking.
    availability.set_availability(worker, "Available")
    booking_service = BookingService(path, StubPricing(), broadcaster=broadcaster)
    booking = booking_service.create_booking(db[1], worker, db[3], db[4])
    booking_service.accept_booking(worker, booking["booking_id"])
    with pytest.raises(ProtocolError) as error:
        availability.set_availability(worker, "Available")
    assert error.value.code == "ACTIVE_BOOKING_EXISTS"


def test_accept_and_complete_publish_availability_events(db):
    path, customer, worker, category, area = db
    broadcaster = EventBroadcaster()
    events = []
    broadcaster.subscribe(events.append)
    service = BookingService(path, StubPricing(), broadcaster=broadcaster)
    booking = service.create_booking(customer, worker, category, area)
    service.accept_booking(worker, booking["booking_id"])
    service.start_booking(worker, booking["booking_id"])
    service.complete_booking(worker, booking["booking_id"])
    availability_events = [event for event in events if event["event"] == "availability.changed"]
    assert [event["data"]["availability"] for event in availability_events] == ["Busy", "Available"]
