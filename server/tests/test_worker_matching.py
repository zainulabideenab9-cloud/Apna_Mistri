"""Worker matching integration tests using the repository's actual seed CSVs."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.errors import ProtocolError
from app.services.worker_search_service import WorkerSearchService


@pytest.fixture
def db(tmp_path):
    project_seed = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(project_seed / filename, seed_dir / filename)
    db_path = tmp_path / "matching.sqlite3"
    initialize_schema(db_path)
    seed_database(db_path, seed_dir)
    return db_path


def _insert_worker(conn, label, area, status="Approved", availability="Available",
                   category="electrician", trust=50, index=0):
    phone = f"030{index:08d}"
    cnic = f"{3520200000000 + index:013d}"
    cursor = conn.execute(
        "INSERT INTO users (name, role, phone, password_hash, is_active) "
        "VALUES (?, 'worker', ?, ?, 1)",
        (label, phone, "not-for-output"),
    )
    user_id = int(cursor.lastrowid)
    conn.execute(
        "INSERT INTO worker_profiles "
        "(user_id, cnic, service_category_id, area_id, experience, "
        "verification_status, trust_score, availability) "
        "VALUES (?, ?, ?, ?, 2, ?, ?, ?)",
        (user_id, cnic, category, area, status, trust, availability),
    )
    return user_id


def test_same_area_before_adjacent_and_privacy(db):
    conn = get_connection(db)
    try:
        _insert_worker(conn, "nearby", "gulberg", trust=40, index=1)
        _insert_worker(conn, "adjacent", "model_town", trust=99, index=2)
        conn.commit()
    finally:
        conn.close()
    result = WorkerSearchService(db).search_workers("electrician", "gulberg")
    assert len(result) == 2
    assert result[0]["area_id"] == "gulberg"
    assert result[1]["area_id"] == "model_town"
    assert result[0]["match_tier"] == 0 and result[1]["match_tier"] == 1
    assert not ({"cnic", "phone", "password_hash"} & set(result[0]))


def test_adjacent_fallback_and_non_neighbor_excluded(db):
    conn = get_connection(db)
    try:
        _insert_worker(conn, "adjacent", "model_town", index=3)
        _insert_worker(conn, "bahria", "bahria_town", index=4)
        conn.commit()
    finally:
        conn.close()
    result = WorkerSearchService(db).search_workers("electrician", "gulberg")
    assert len(result) == 1
    assert result[0]["area_id"] == "model_town"
    assert result[0]["match_tier"] == 1


def test_status_and_category_filters(db):
    conn = get_connection(db)
    try:
        _insert_worker(conn, "pending", "gulberg", status="Pending", index=5)
        _insert_worker(conn, "rejected", "gulberg", status="Rejected", index=6)
        _insert_worker(conn, "busy", "gulberg", availability="Busy", index=7)
        _insert_worker(conn, "wrong", "gulberg", category="plumber", index=8)
        conn.commit()
    finally:
        conn.close()
    assert WorkerSearchService(db).search_workers("electrician", "gulberg") == []


def test_invalid_category_area_and_limit(db):
    service = WorkerSearchService(db)
    with pytest.raises(ProtocolError):
        service.search_workers("not-a-category", "gulberg")
    with pytest.raises(ProtocolError):
        service.search_workers("electrician", "not-an-area")
    with pytest.raises(ProtocolError):
        service.search_workers("electrician", "gulberg", 0)


def test_thirty_worker_search_count(db):
    conn = get_connection(db)
    try:
        for i in range(30):
            _insert_worker(conn, f"worker-{i:02}", "gulberg", index=100 + i)
        conn.commit()
    finally:
        conn.close()
    assert len(WorkerSearchService(db).search_workers("electrician", "gulberg", 50)) == 30
