"""Administrator service integration tests using the real seed CSV files."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.errors import ProtocolError
from app.services.admin_service import AdminService


@pytest.fixture
def db(tmp_path):
    source = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed = tmp_path / "seed"
    seed.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(source / filename, seed / filename)
    path = tmp_path / "admin.sqlite3"
    initialize_schema(path)
    seed_database(path, seed)
    conn = get_connection(path)
    try:
        def user(name, phone, role):
            return int(conn.execute(
                "INSERT INTO users (name,phone,password_hash,role,is_active) VALUES (?,?,? ,?,1)",
                (name, phone, "test-hash", role),
            ).lastrowid)
        admin = user("Admin", "03090000001", "administrator")
        customer = user("Customer", "03090000002", "customer")
        worker = user("Worker", "03090000003", "worker")
        category = conn.execute(
            "SELECT category_id FROM job_categories WHERE is_active=1 LIMIT 1"
        ).fetchone()[0]
        area = conn.execute(
            "SELECT area_id FROM areas WHERE is_active=1 LIMIT 1"
        ).fetchone()[0]
        conn.execute(
            """INSERT INTO worker_profiles
               (user_id,cnic,service_category_id,area_id,experience,
                verification_status,verification_reason,trust_score,availability)
               VALUES (?, '3520212345801', ?, ?, 4, 'Pending', NULL, 50, 'Available')""",
            (worker, category, area),
        )
        conn.commit()
    finally:
        conn.close()
    return path, admin, customer, worker, category, area


def test_approve_reject_and_mask_worker_cnic(db):
    path, admin, _customer, worker, *_ = db
    service = AdminService(path)
    approved = service.approve_worker(admin, worker, "Documents checked")
    assert approved["verification_status"] == "Approved"
    assert approved["cnic_masked"].endswith("5801")
    assert not ({"cnic", "phone", "password_hash"} & set(approved))
    with pytest.raises(ProtocolError):
        service.reject_worker(admin, worker, "")
    rejected = service.reject_worker(admin, worker, "Invalid documents")
    assert rejected["verification_status"] == "Rejected"
    assert rejected["availability"] == "Busy"


def test_reject_active_worker_refused_and_non_admin_denied(db):
    path, admin, customer, worker, category, area = db
    conn = get_connection(path)
    try:
        booking_id = conn.execute(
            """INSERT INTO bookings
               (customer_user_id,worker_user_id,category_id,area_id,job_description,status)
               VALUES (?,?,?,?,?,'Accepted')""",
            (customer, worker, category, area, "Active job"),
        ).lastrowid
        conn.commit()
    finally:
        conn.close()
    service = AdminService(path)
    with pytest.raises(ProtocolError) as error:
        service.reject_worker(admin, worker, "Rejected")
    assert error.value.code == "ACTIVE_BOOKING_EXISTS"
    with pytest.raises(ProtocolError) as denied:
        service.list_workers(customer)
    assert denied.value.code == "FORBIDDEN"


def test_dashboard_counts_reconcile_and_area_category_management(db):
    path, admin, _customer, _worker, category, area = db
    service = AdminService(path)
    summary = service.dashboard_summary(admin)
    conn = get_connection(path)
    try:
        assert sum(summary["users_by_role"].values()) == conn.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]
        assert sum(summary["workers_by_verification"].values()) == conn.execute(
            "SELECT COUNT(*) FROM worker_profiles"
        ).fetchone()[0]
    finally:
        conn.close()

    new_area = service.upsert_area(
        admin, "chunk4_test_area", "Chunk 4 Test Area", 31.5, 74.3, area
    )
    assert new_area["area_id"] == "chunk4_test_area"
    assert new_area["neighbor_area_ids"] == area
    with pytest.raises(ProtocolError):
        service.upsert_area(admin, "bad_area", "Bad Area", 31.5, 74.3, "unknown_area")
    assert service.set_area_active(admin, "chunk4_test_area", False)["is_active"] == 0
    updated = service.update_category(admin, category, category_name="Updated category")
    assert updated["category_name"] == "Updated category"
    with pytest.raises(ProtocolError):
        service.update_category(admin, "not-a-real-category", category_name="New category")


def test_retrain_success_and_failure_are_audited(db):
    path, admin, *_ = db
    service = AdminService(path, train_fn=lambda _db: {
        "model_path": "/tmp/model.pkl", "rows": 80, "mae_pkr": 123.4,
        "categories": ["electrician"],
    })
    result = service.retrain_price_model(admin)
    assert result["rows"] == 80
    conn = get_connection(path)
    try:
        assert conn.execute(
            "SELECT COUNT(*) FROM event_logs WHERE event_type='model.retrained'"
        ).fetchone()[0] == 1
    finally:
        conn.close()

    def fail(_db):
        raise ProtocolError("INSUFFICIENT_TRAINING_DATA", "Not enough rows.", status=422)
    failing = AdminService(path, train_fn=fail)
    with pytest.raises(ProtocolError):
        failing.retrain_price_model(admin)
    conn = get_connection(path)
    try:
        row = conn.execute(
            "SELECT event_data_json FROM event_logs WHERE event_type='model.retrain_failed'"
        ).fetchone()
        assert row is not None and "INSUFFICIENT_TRAINING_DATA" in row[0]
    finally:
        conn.close()
