"""Trust formula and persistence tests using real reference seed CSVs."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.errors import ProtocolError
from app.trust.score_calculator import compute_trust_score
from app.trust.recompute import recompute_worker_trust


def test_formula_baseline_and_effects():
    assert compute_trust_score([], 0, 0) == 50
    assert compute_trust_score([5, 5], 0, 0) > 50
    assert compute_trust_score([1, 1], 0, 0) < 50
    assert compute_trust_score([], 1, 0) == 40
    assert compute_trust_score([], 0, 100) == 60
    assert compute_trust_score([5] * 100, 0, 20) == 84.0
    assert compute_trust_score([1] * 100, 4, 0) == 0


def test_invalid_rating():
    with pytest.raises(ProtocolError):
        compute_trust_score([0], 0, 0)
    with pytest.raises(ProtocolError):
        compute_trust_score([6], 0, 0)


@pytest.fixture
def trust_db(tmp_path):
    project_seed = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(project_seed / filename, seed_dir / filename)
    db_path = tmp_path / "trust.sqlite3"
    initialize_schema(db_path)
    seed_database(db_path, seed_dir)
    conn = get_connection(db_path)
    try:
        worker_cursor = conn.execute(
            "INSERT INTO users (name, role, phone, password_hash, is_active) "
            "VALUES ('Worker','worker','03011111111','hash',1)"
        )
        worker_id = int(worker_cursor.lastrowid)
        customer_cursor = conn.execute(
            "INSERT INTO users (name, role, phone, password_hash, is_active) "
            "VALUES ('Customer','customer','03022222222','hash',1)"
        )
        customer_id = int(customer_cursor.lastrowid)
        conn.execute(
            "INSERT INTO worker_profiles "
            "(user_id, cnic, service_category_id, area_id, experience, "
            "verification_status, trust_score, availability) "
            "VALUES (?, '3520212345671','electrician',"
            "(SELECT area_id FROM areas LIMIT 1),1,'Approved',5,'Available')",
            (worker_id,),
        )
        conn.commit()
    finally:
        conn.close()
    return db_path, worker_id, customer_id


def _insert_minimal_row(conn, table: str, values: dict):
    """Insert required fields using actual schema defaults for unrelated columns."""
    info = conn.execute(f"PRAGMA table_info({table})").fetchall()
    columns = []
    data = []
    for column in info:
        name = column["name"]
        if name in values:
            columns.append(name)
            data.append(values[name])
        elif column["notnull"] and column["dflt_value"] is None and not column["pk"]:
            # Known schema-specific required values for common booking fields.
            defaults = {
                "service_description": "Test service",
                "scheduled_date": "2026-12-03",
                "scheduled_time": "10:00",
                "address": "Test address, Lahore",
                "status": "Completed",
                "rating": 5,
                "comment": "Test rating",
                "complaint_type": "service_quality",
                "description": "Test complaint",
                "created_at": "2026-12-03T00:00:00",
                "updated_at": "2026-12-03T00:00:00",
            }
            if name in defaults:
                columns.append(name)
                data.append(defaults[name])
    placeholders = ", ".join("?" for _ in columns)
    sql_columns = ", ".join(columns)
    cursor = conn.execute(
        f"INSERT INTO {table} ({sql_columns}) VALUES ({placeholders})", data
    )
    return int(cursor.lastrowid)


def test_recompute_updates_idempotently_and_ignores_unupheld(trust_db):
    db_path, worker_id, customer_id = trust_db
    conn = get_connection(db_path)
    try:
        area_id = conn.execute("SELECT area_id FROM areas LIMIT 1").fetchone()[0]
        category_id = conn.execute(
            "SELECT category_id FROM job_categories LIMIT 1"
        ).fetchone()[0]
        booking_id = _insert_minimal_row(
            conn,
            "bookings",
            {
                "customer_user_id": customer_id,
                "worker_user_id": worker_id,
                "category_id": category_id,
                "area_id": area_id,
                "status": "Completed",
            },
        )
        _insert_minimal_row(
            conn,
            "ratings",
            {
                "booking_id": booking_id,
                "customer_user_id": customer_id,
                "worker_user_id": worker_id,
                "rating": 5,
            },
        )
        _insert_minimal_row(
            conn,
            "complaints",
            {
                "booking_id": booking_id,
                "customer_user_id": customer_id,
                "worker_user_id": worker_id,
                "description": "Test complaint",
                "status": "Resolved",
                "decision": "NotUpheld",
            },
        )
        conn.commit()
    finally:
        conn.close()
    first = recompute_worker_trust(db_path, worker_id)
    second = recompute_worker_trust(db_path, worker_id)
    assert first == second
    assert first == 74.5


def test_unknown_worker_404(trust_db):
    db_path, _worker_id, _customer_id = trust_db
    with pytest.raises(ProtocolError):
        recompute_worker_trust(db_path, 999999)
