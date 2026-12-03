"""Worker subscription ownership, status and date validation tests."""
from __future__ import annotations

import shutil
from datetime import date, timedelta
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.errors import ProtocolError
from app.services.subscription_service import SubscriptionService


@pytest.fixture
def db(tmp_path):
    source = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed = tmp_path / "seed"
    seed.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(source / filename, seed / filename)
    path = tmp_path / "subs.sqlite3"
    initialize_schema(path)
    seed_database(path, seed)
    conn = get_connection(path)
    try:
        def user(name, phone, role):
            return int(conn.execute(
                "INSERT INTO users (name,phone,password_hash,role,is_active) VALUES (?,?,? ,?,1)",
                (name, phone, "hash", role),
            ).lastrowid)
        admin = user("Admin", "03091000001", "administrator")
        worker1 = user("Worker 1", "03091000002", "worker")
        worker2 = user("Worker 2", "03091000003", "worker")
        category = conn.execute("SELECT category_id FROM job_categories LIMIT 1").fetchone()[0]
        area = conn.execute("SELECT area_id FROM areas LIMIT 1").fetchone()[0]
        conn.execute(
            """INSERT INTO worker_profiles
               (user_id,cnic,service_category_id,area_id,experience,verification_status)
               VALUES (?, '3520212345811', ?, ?, 1, 'Approved')""",
            (worker1, category, area),
        )
        conn.execute(
            """INSERT INTO worker_profiles
               (user_id,cnic,service_category_id,area_id,experience,verification_status)
               VALUES (?, '3520212345812', ?, ?, 1, 'Approved')""",
            (worker2, category, area),
        )
        conn.commit()
    finally:
        conn.close()
    return path, admin, worker1, worker2


def test_admin_create_worker_isolation_active_and_expired(db):
    path, admin, worker1, worker2 = db
    service = SubscriptionService(path)
    future = (date.today() + timedelta(days=30)).isoformat()
    past = (date.today() - timedelta(days=30)).isoformat()
    active = service.create_subscription(admin, worker1, "Gold", expires_at=future)
    expired = service.create_subscription(admin, worker1, "Old plan", expires_at=past)
    other = service.create_subscription(admin, worker2, "Silver", expires_at=future)
    assert service.get_active_subscription(worker1)["subscription_id"] == active["subscription_id"]
    assert all(row["worker_user_id"] == worker1 for row in service.list_worker_subscriptions(worker1))
    assert other["worker_user_id"] == worker2
    assert service.get_active_subscription(worker2)["subscription_id"] == other["subscription_id"]
    assert service.update_subscription_status(admin, active["subscription_id"], "Cancelled")["status"] == "Cancelled"
    assert service.get_active_subscription(worker1) is None
    assert expired["status"] == "Active"


def test_subscription_validation_and_non_admin_denied(db):
    path, admin, worker1, _worker2 = db
    service = SubscriptionService(path)
    with pytest.raises(ProtocolError) as denied:
        service.create_subscription(worker1, worker1, "Gold")
    assert denied.value.code == "FORBIDDEN"
    with pytest.raises(ProtocolError):
        service.create_subscription(admin, worker1, "Gold", starts_at="2026-12-10", expires_at="2026-12-01")
    with pytest.raises(ProtocolError):
        service.create_subscription(admin, worker1, "Gold", starts_at="not-a-date")
