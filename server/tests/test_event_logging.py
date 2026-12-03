"""Event-log sanitization, filtering and authorization tests."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.errors import ProtocolError
from app.services.event_log_service import EventLogService, sanitize_event_data


@pytest.fixture
def db(tmp_path):
    source = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed = tmp_path / "seed"
    seed.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(source / filename, seed / filename)
    path = tmp_path / "events.sqlite3"
    initialize_schema(path)
    seed_database(path, seed)
    conn = get_connection(path)
    try:
        admin = int(conn.execute(
            "INSERT INTO users (name,phone,password_hash,role,is_active) VALUES ('Admin','03092000001','hash','administrator',1)"
        ).lastrowid)
        customer = int(conn.execute(
            "INSERT INTO users (name,phone,password_hash,role,is_active) VALUES ('Customer','03092000002','hash','customer',1)"
        ).lastrowid)
        conn.commit()
    finally:
        conn.close()
    return path, admin, customer


def test_sanitize_recursively_removes_sensitive_keys():
    raw = {
        "ok": 1, "Password": "x", "nested": [
            {"PHONE": "030", "safe": "yes", "inner": {"cNiC": "123", "token": "t"}},
            {"password_hash": "hash"},
        ],
    }
    assert sanitize_event_data(raw) == {
        "ok": 1, "nested": [{"safe": "yes", "inner": {}}, {}]
    }


def test_log_and_list_admin_filter_and_limit(db):
    path, admin, customer = db
    service = EventLogService(path)
    logged = service.log_event(
        customer, "booking.created", "booking", 42,
        {"safe": True, "phone": "030", "nested": [{"cnic": "x", "value": 3}]},
    )
    assert logged["data"] == {"safe": True, "nested": [{"value": 3}]}
    service.log_event(admin, "rating.created", "rating", 5, {"rating": 5})
    events = service.list_events(admin, event_type="booking.created")
    assert len(events) == 1 and events[0]["event_type"] == "booking.created"
    with pytest.raises(ProtocolError) as denied:
        service.list_events(customer)
    assert denied.value.code == "FORBIDDEN"
    with pytest.raises(ProtocolError):
        service.list_events(admin, limit=101)
