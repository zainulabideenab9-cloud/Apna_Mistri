"""Weekly summary aggregation tests with fixed half-open date boundaries."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.errors import ProtocolError
from app.services.weekly_summary_service import WeeklySummaryService


@pytest.fixture
def db(tmp_path):
    source = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed = tmp_path / "seed"
    seed.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(source / filename, seed / filename)
    path = tmp_path / "weekly.sqlite3"
    initialize_schema(path)
    seed_database(path, seed)
    conn = get_connection(path)
    try:
        def add_user(name, phone, role, created):
            return int(conn.execute(
                """INSERT INTO users (name,phone,password_hash,role,is_active,created_at)
                   VALUES (?,?,? ,?,1,?)""",
                (name, phone, "hash", role, created),
            ).lastrowid)
        admin = add_user("Admin", "03093000001", "administrator", "2026-11-29 10:00:00")
        customer = add_user("Customer", "03093000002", "customer", "2026-11-30 09:00:00")
        worker = add_user("Worker", "03093000003", "worker", "2026-11-30 09:00:00")
        category = conn.execute("SELECT category_id FROM job_categories LIMIT 1").fetchone()[0]
        area = conn.execute("SELECT area_id FROM areas LIMIT 1").fetchone()[0]
        conn.execute(
            """INSERT INTO worker_profiles
               (user_id,cnic,service_category_id,area_id,experience,
                verification_status,created_at)
               VALUES (?, '3520212345821', ?, ?, 2, 'Approved','2026-11-30 09:30:00')""",
            (worker, category, area),
        )
        # A second customer at the exclusive end boundary must not be counted.
        end_customer = add_user("End Customer", "03093000004", "customer", "2026-12-07 00:00:00")

        booking_inside = int(conn.execute(
            """INSERT INTO bookings
               (customer_user_id,worker_user_id,category_id,area_id,job_description,
                status,created_at,updated_at)
               VALUES (?,?,?,?,?,'Completed','2026-12-01 10:00:00','2026-12-02 11:00:00')""",
            (customer, worker, category, area, "Completed in range"),
        ).lastrowid)
        booking_cancelled = int(conn.execute(
            """INSERT INTO bookings
               (customer_user_id,worker_user_id,category_id,area_id,job_description,
                status,created_at,updated_at)
               VALUES (?,?,?,?,?,'Cancelled','2026-12-03 10:00:00','2026-12-04 11:00:00')""",
            (customer, worker, category, area, "Cancelled in range"),
        ).lastrowid)
        conn.execute(
            """INSERT INTO bookings
               (customer_user_id,worker_user_id,category_id,area_id,job_description,
                status,created_at,updated_at)
               VALUES (?,?,?,?,?,'Completed','2026-12-07 00:00:00','2026-12-07 00:00:00')""",
            (end_customer, worker, category, area, "At end boundary"),
        )
        conn.execute(
            """INSERT INTO ratings
               (booking_id,customer_user_id,worker_user_id,rating,review,created_at)
               VALUES (?,?,?,?,?,'2026-12-05 10:00:00')""",
            (booking_inside, customer, worker, 5, "Great"),
        )
        complaint_id = int(conn.execute(
            """INSERT INTO complaints
               (booking_id,customer_user_id,worker_user_id,description,status,
                decision,created_at,resolved_at)
               VALUES (?,?,?,'Complaint','Resolved','NotUpheld',
                       '2026-12-02 10:00:00','2026-12-06 10:00:00')""",
            (booking_inside, customer, worker),
        ).lastrowid)
        conn.execute(
            """INSERT INTO complaints
               (booking_id,customer_user_id,worker_user_id,description,status,
                decision,created_at)
               VALUES (?,?,?,'At end complaint','Open',NULL,'2026-12-07 00:00:00')""",
            (booking_inside, customer, worker),
        )
        conn.execute(
            """INSERT INTO subscriptions
               (worker_user_id,plan_name,status,starts_at,expires_at,created_at)
               VALUES (?, 'Weekly','Active','2026-12-01','2026-12-31','2026-12-03 10:00:00')""",
            (worker,),
        )
        conn.execute(
            """INSERT INTO event_logs
               (actor_user_id,event_type,entity_type,entity_id,event_data_json,created_at)
               VALUES (?, 'booking.created','booking',?,'{}','2026-12-01 10:00:00')""",
            (customer, str(booking_inside)),
        )
        conn.execute(
            """INSERT INTO event_logs
               (actor_user_id,event_type,entity_type,entity_id,event_data_json,created_at)
               VALUES (?, 'rating.created','rating','1','{}','2026-12-05 10:00:00')""",
            (customer,),
        )
        conn.execute(
            """INSERT INTO event_logs
               (actor_user_id,event_type,entity_type,entity_id,event_data_json,created_at)
               VALUES (?, 'end.boundary','test','1','{}','2026-12-07 00:00:00')""",
            (admin,),
        )
        conn.commit()
    finally:
        conn.close()
    return path, admin, customer, end_customer


def test_weekly_counts_and_exclusive_end_boundary(db):
    path, admin, _customer, _end_customer = db
    result = WeeklySummaryService(path).weekly_summary(admin, "2026-11-30")
    assert result["week_start"] == "2026-11-30"
    assert result["week_end_exclusive"] == "2026-12-07"
    assert result["new_users"] == 2
    assert result["new_workers"] == 1
    assert result["bookings_created"] == 2
    assert result["bookings_completed"] == 1
    assert result["bookings_cancelled"] == 1
    assert result["ratings_created"] == 1
    assert result["complaints_created"] == 1
    assert result["complaints_resolved"] == 1
    assert result["subscriptions_created"] == 1
    assert result["events_by_type"] == {"booking.created": 1, "rating.created": 1}


def test_weekly_summary_requires_admin_and_valid_date(db):
    path, _admin, customer, _end_customer = db
    service = WeeklySummaryService(path)
    with pytest.raises(ProtocolError) as denied:
        service.weekly_summary(customer, "2026-11-30")
    assert denied.value.code == "FORBIDDEN"
    with pytest.raises(ProtocolError):
        service.weekly_summary(customer, "not-a-date")
