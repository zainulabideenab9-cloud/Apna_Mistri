"""Customer complaint privacy and administrator resolution tests."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.errors import ProtocolError
from app.services.booking_service import BookingService
from app.services.complaint_service import ComplaintService


class StubPricing:
    def estimate(self, category_id, area_id):
        return {"estimated_min_pkr": 800, "estimated_max_pkr": 1200}


@pytest.fixture
def db(tmp_path):
    source = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed = tmp_path / "seed"
    seed.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(source / filename, seed / filename)
    path = tmp_path / "complaints.sqlite3"
    initialize_schema(path)
    seed_database(path, seed)
    conn = get_connection(path)
    try:
        def user(name, role, n):
            return int(conn.execute(
                "INSERT INTO users (name,phone,password_hash,role,is_active) VALUES (?,?,?, ?,1)",
                (name, f"033{n:08d}", "hash", role),
            ).lastrowid)
        customer = user("Customer", "customer", 1)
        other_customer = user("Other customer", "customer", 2)
        worker = user("Worker", "worker", 3)
        admin = user("Admin", "administrator", 4)
        non_admin = user("Not admin", "customer", 5)
        category = conn.execute("SELECT category_id FROM job_categories LIMIT 1").fetchone()[0]
        area = conn.execute("SELECT area_id FROM areas LIMIT 1").fetchone()[0]
        conn.execute(
            """INSERT INTO worker_profiles
               (user_id,cnic,service_category_id,area_id,experience,verification_status,availability)
               VALUES (?, '3520212345701', ?, ?, 2,'Approved','Available')""",
            (worker, category, area),
        )
        conn.commit()
    finally:
        conn.close()
    return path, customer, other_customer, worker, admin, non_admin, category, area


def _completed_booking(db):
    path, customer, _other, worker, *_rest, category, area = db
    service = BookingService(path, StubPricing())
    booking = service.create_booking(customer, worker, category, area)
    service.accept_booking(worker, booking["booking_id"])
    service.start_booking(worker, booking["booking_id"])
    service.complete_booking(worker, booking["booking_id"])
    return booking


def test_create_customer_scoped_complaint_and_resolution_decisions(db):
    path, customer, other, worker, admin, non_admin, *_ = db
    booking = _completed_booking(db)
    service = ComplaintService(path)
    complaint = service.create_complaint(customer, booking["booking_id"], "The repair failed.")
    assert complaint["status"] == "Open"
    assert service.list_customer_complaints(customer)[0]["complaint_id"] == complaint["complaint_id"]
    assert service.list_customer_complaints(other) == []

    not_upheld = service.resolve_complaint(admin, complaint["complaint_id"], "NotUpheld", "Reviewed.")
    assert not_upheld["decision"] == "NotUpheld"
    with pytest.raises(ProtocolError):
        service.resolve_complaint(admin, complaint["complaint_id"], "Upheld")
    with pytest.raises(ProtocolError):
        service.resolve_complaint(non_admin, complaint["complaint_id"], "Upheld")


def test_upheld_complaint_recomputes_trust(db):
    path, customer, _other, worker, admin, *_ = db
    booking = _completed_booking(db)
    service = ComplaintService(path)
    complaint = service.create_complaint(customer, booking["booking_id"], "Worker damaged property.")
    result = service.resolve_complaint(admin, complaint["complaint_id"], "Upheld")
    assert result["decision"] == "Upheld"
    # One completed job contributes 0.5; one upheld complaint deducts 10.
    assert result["trust_score"] == 40.5
    conn = get_connection(path)
    try:
        stored = conn.execute(
            "SELECT trust_score FROM worker_profiles WHERE user_id=?", (worker,)
        ).fetchone()[0]
        assert stored == 40.5
    finally:
        conn.close()
