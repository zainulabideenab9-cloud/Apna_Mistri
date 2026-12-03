"""SRS acceptance tests for the Apna Mistri end-to-end backend flows.

Assumptions: the project root contains the existing Android worker screens and
server/data/seed CSVs; Dispatcher accepts an AuthService instance, whose db_path
is used to construct the remaining services. Test users are isolated per test DB.
"""
from __future__ import annotations

import shutil
import time
from pathlib import Path
from typing import Any

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.dispatcher import Dispatcher
from app.services.auth_service import AuthService
from app.security.passwords import hash_password


PASSWORD = "AcceptTest!2026"


@pytest.fixture
def acceptance_env(tmp_path: Path) -> dict[str, Any]:
    """Create a seeded temporary database and a dispatcher using that database."""
    server_dir = Path(__file__).resolve().parents[1]
    project_dir = server_dir.parent
    source_seed = server_dir / "data" / "seed"
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(source_seed / filename, seed_dir / filename)

    db_path = tmp_path / "acceptance.sqlite3"
    initialize_schema(db_path)
    seed_database(db_path, seed_dir)
    dispatcher = Dispatcher(auth_service=AuthService(db_path))

    conn = get_connection(db_path)
    try:
        category_row = conn.execute(
            "SELECT category_id FROM job_categories WHERE is_active=1 "
            "ORDER BY CASE category_id "
            "WHEN 'electrician' THEN 1 WHEN 'plumber' THEN 2 "
            "WHEN 'ac_technician' THEN 3 WHEN 'motor_mechanic' THEN 4 "
            "WHEN 'carpenter' THEN 5 WHEN 'painter' THEN 6 ELSE 7 END LIMIT 1"
        ).fetchone()
        area_row = conn.execute(
            "SELECT area_id FROM areas WHERE is_active=1 AND area_id='gulberg'"
        ).fetchone()
        if area_row is None:
            area_row = conn.execute(
                "SELECT area_id FROM areas WHERE is_active=1 ORDER BY area_id LIMIT 1"
            ).fetchone()
        category_id = str(category_row["category_id"])
        area_id = str(area_row["area_id"])
    finally:
        conn.close()

    return {
        "db_path": db_path,
        "dispatcher": dispatcher,
        "project_dir": project_dir,
        "category_id": category_id,
        "area_id": area_id,
    }


def _dispatch(
    dispatcher: Dispatcher,
    action: str,
    payload: dict[str, Any] | None = None,
    token: str | None = None,
) -> dict[str, Any]:
    """Call the real dispatcher using its request_id/action/payload contract."""
    body = dict(payload or {})
    if token is not None:
        body["token"] = token
    return dispatcher.dispatch({
        "request_id": f"accept-{action}",
        "action": action,
        "payload": body,
    })


def _data(response: dict[str, Any]) -> Any:
    assert response.get("success") is True, response
    return response["data"]


def _register_customer(
    dispatcher: Dispatcher,
    phone: str = "03011110001",
    name: str = "Acceptance Customer",
) -> tuple[dict[str, Any], str]:
    registered = _dispatch(dispatcher, "auth.register", {
        "name": name,
        "phone": phone,
        "password": PASSWORD,
        "role": "customer",
    })
    _data(registered)
    logged_in = _data(_dispatch(dispatcher, "auth.login", {
        "phone": phone,
        "password": PASSWORD,
    }))
    assert logged_in["role"] == "customer"
    return logged_in, logged_in["token"]


def _register_worker(
    dispatcher: Dispatcher,
    category_id: str,
    area_id: str,
    phone: str = "03022220001",
    cnic: str = "3520212345601",
    name: str = "Acceptance Worker",
) -> tuple[dict[str, Any], str]:
    registered = _dispatch(dispatcher, "auth.register", {
        "name": name,
        "phone": phone,
        "password": PASSWORD,
        "role": "worker",
        "cnic": cnic,
        "service_category_id": category_id,
        "area_id": area_id,
        "experience": "4 years",
    })
    registration_data = _data(registered)
    logged_in = _data(_dispatch(dispatcher, "auth.login", {
        "phone": phone,
        "password": PASSWORD,
    }))
    assert logged_in["role"] == "worker"
    return {**registration_data, **logged_in}, logged_in["token"]


def _create_direct_user(
    db_path: Path,
    *,
    name: str,
    phone: str,
    role: str,
    password: str = PASSWORD,
) -> int:
    conn = get_connection(db_path)
    try:
        cursor = conn.execute(
            "INSERT INTO users (name, phone, password_hash, role, is_active) "
            "VALUES (?, ?, ?, ?, 1)",
            (name, phone, hash_password(password), role),
        )
        user_id = int(cursor.lastrowid)
        conn.commit()
        return user_id
    finally:
        conn.close()


def _create_approved_worker(
    db_path: Path,
    category_id: str,
    area_id: str,
    index: int,
    *,
    status: str = "Approved",
    availability: str = "Available",
) -> int:
    """Insert a worker with SQLite-generated integer IDs and unique phone/CNIC."""
    phone = f"0307000{index:04d}"
    cnic = f"35202{index:08d}"
    user_id = _create_direct_user(
        db_path,
        name=f"Worker {index}",
        phone=phone,
        role="worker",
    )
    conn = get_connection(db_path)
    try:
        conn.execute(
            """INSERT INTO worker_profiles
               (user_id, cnic, service_category_id, area_id, experience,
                verification_status, trust_score, availability)
               VALUES (?, ?, ?, ?, ?, ?, 50, ?)""",
            (user_id, cnic, category_id, area_id, "4 years", status, availability),
        )
        conn.commit()
    finally:
        conn.close()
    return user_id


def _login_worker(dispatcher: Dispatcher, phone: str) -> tuple[dict[str, Any], str]:
    data = _data(_dispatch(dispatcher, "auth.login", {
        "phone": phone,
        "password": PASSWORD,
    }))
    return data, data["token"]


def _create_booking(
    dispatcher: Dispatcher,
    customer_token: str,
    worker_user_id: int,
    category_id: str,
    area_id: str,
) -> dict[str, Any]:
    return _data(_dispatch(dispatcher, "customer.bookings.create", {
        "worker_user_id": worker_user_id,
        "category_id": category_id,
        "area_id": area_id,
        "job_description": "Acceptance test home repair",
    }, customer_token))


def _admin_login(
    db_path: Path,
    dispatcher: Dispatcher,
) -> tuple[int, str]:
    admin_id = _create_direct_user(
        db_path,
        name="Acceptance Administrator",
        phone="03099990001",
        role="administrator",
    )
    data = _data(_dispatch(dispatcher, "auth.login", {
        "phone": "03099990001",
        "password": PASSWORD,
    }))
    assert data["role"] == "administrator"
    return admin_id, data["token"]


def test_ac01_booking_created_in_four_api_steps(acceptance_env):
    """AC-01: register, login, search and create a booking in four API calls."""
    dispatcher = acceptance_env["dispatcher"]
    db_path = acceptance_env["db_path"]
    category_id = acceptance_env["category_id"]
    area_id = acceptance_env["area_id"]
    _create_approved_worker(db_path, category_id, area_id, 1)

    _, customer_token = _register_customer(dispatcher)
    search = _data(_dispatch(dispatcher, "customer.workers.search", {
        "category_id": category_id, "area_id": area_id, "limit": 20,
    }, customer_token))
    workers = search["workers"]
    assert workers, "The approved worker should be discoverable."
    booking = _data(_dispatch(dispatcher, "customer.bookings.create", {
        "worker_user_id": workers[0]["worker_user_id"],
        "category_id": category_id,
        "area_id": area_id,
        "job_description": "Fix a leaking kitchen tap",
    }, customer_token))
    assert booking["status"] == "Pending"


def test_ac02_search_filters_workers_and_finishes_quickly(acceptance_env):
    """AC-02: only approved/available workers are returned within the local target."""
    db_path = acceptance_env["db_path"]
    dispatcher = acceptance_env["dispatcher"]
    category_id = acceptance_env["category_id"]
    area_id = acceptance_env["area_id"]
    expected_ids = {
        _create_approved_worker(db_path, category_id, area_id, index)
        for index in range(1, 5)
    }
    pending_id = _create_approved_worker(
        db_path, category_id, area_id, 5, status="Pending"
    )
    _create_approved_worker(
        db_path, category_id, area_id, 6, availability="Busy"
    )
    _, customer_token = _register_customer(dispatcher)

    started = time.perf_counter()
    response = _dispatch(dispatcher, "customer.workers.search", {
        "category_id": category_id, "area_id": area_id, "limit": 50,
    }, customer_token)
    elapsed = time.perf_counter() - started
    workers = _data(response)["workers"]
    returned_ids = {item["worker_user_id"] for item in workers}

    assert expected_ids.issubset(returned_ids)
    assert pending_id not in returned_ids
    assert len(returned_ids) == 4
    assert all(item["availability"] == "Available" for item in workers)
    assert elapsed < 3.0


def test_ac03_pricing_estimate_has_structured_model_or_range_response(acceptance_env):
    """AC-03: all seven categories return either a model error or a valid PKR range."""
    dispatcher = acceptance_env["dispatcher"]
    _, customer_token = _register_customer(dispatcher)
    categories = [
        "electrician", "plumber", "ac_technician", "motor_mechanic",
        "carpenter", "painter", "general_technician",
    ]
    for category_id in categories:
        response = _dispatch(dispatcher, "customer.pricing.estimate", {
            "category_id": category_id,
            "area_id": acceptance_env["area_id"],
        }, customer_token)
        assert isinstance(response, dict)
        assert "success" in response
        if response["success"]:
            data = response["data"]
            assert data["category_id"] == category_id
            assert data["currency"] == "PKR"
            assert data["is_estimate"] is True
            assert isinstance(data["estimated_min_pkr"], (int, float))
            assert isinstance(data["estimated_max_pkr"], (int, float))
            assert data["estimated_min_pkr"] <= data["estimated_max_pkr"]
        else:
            assert response["error"]["code"] == "MODEL_NOT_AVAILABLE"
            assert isinstance(response["error"]["message"], str)
            assert isinstance(response["error"]["status"], int)


def test_ac04_accepting_booking_marks_worker_busy(acceptance_env):
    """AC-04: accept changes availability and the customer search no longer lists worker."""
    dispatcher = acceptance_env["dispatcher"]
    db_path = acceptance_env["db_path"]
    category_id = acceptance_env["category_id"]
    area_id = acceptance_env["area_id"]
    worker_id = _create_approved_worker(db_path, category_id, area_id, 10)
    worker_data, worker_token = _login_worker(dispatcher, "03070000010")
    assert worker_data["user_id"] == worker_id
    _, customer_token = _register_customer(dispatcher)
    booking = _create_booking(dispatcher, customer_token, worker_id, category_id, area_id)

    accepted = _data(_dispatch(dispatcher, "worker.bookings.accept", {
        "booking_id": booking["booking_id"],
    }, worker_token))
    assert accepted["status"] == "Accepted"
    search = _data(_dispatch(dispatcher, "customer.workers.search", {
        "category_id": category_id, "area_id": area_id, "limit": 20,
    }, customer_token))
    assert worker_id not in {item["worker_user_id"] for item in search["workers"]}


def test_ac05_second_booking_for_busy_worker_is_refused(acceptance_env):
    """AC-05: a worker with an accepted booking cannot receive another booking."""
    dispatcher = acceptance_env["dispatcher"]
    db_path = acceptance_env["db_path"]
    category_id = acceptance_env["category_id"]
    area_id = acceptance_env["area_id"]
    worker_id = _create_approved_worker(db_path, category_id, area_id, 11)
    _, worker_token = _login_worker(dispatcher, "03070000011")
    _, customer_token = _register_customer(dispatcher)

    first = _create_booking(dispatcher, customer_token, worker_id, category_id, area_id)
    second = _create_booking(dispatcher, customer_token, worker_id, category_id, area_id)
    _data(_dispatch(dispatcher, "worker.bookings.accept", {
        "booking_id": first["booking_id"],
    }, worker_token))
    refused = _dispatch(dispatcher, "customer.bookings.create", {
        "worker_user_id": worker_id,
        "category_id": category_id,
        "area_id": area_id,
        "job_description": "Another job while busy",
    }, customer_token)
    assert refused["success"] is False
    assert refused["error"]["code"] in {"WORKER_NOT_AVAILABLE", "WORKER_BUSY", "ACTIVE_BOOKING_EXISTS"}
    assert second["status"] == "Pending"


def test_ac06_five_star_rating_increases_worker_trust_score(acceptance_env):
    """AC-06: completing and rating a booking recomputes the worker trust score."""
    dispatcher = acceptance_env["dispatcher"]
    db_path = acceptance_env["db_path"]
    category_id = acceptance_env["category_id"]
    area_id = acceptance_env["area_id"]
    worker_id = _create_approved_worker(db_path, category_id, area_id, 12)
    before_data, worker_token = _login_worker(dispatcher, "03070000012")
    before = float(before_data.get("trust_score", 50))
    _, customer_token = _register_customer(dispatcher)

    booking = _create_booking(dispatcher, customer_token, worker_id, category_id, area_id)
    _data(_dispatch(dispatcher, "worker.bookings.accept", {
        "booking_id": booking["booking_id"],
    }, worker_token))
    _data(_dispatch(dispatcher, "worker.bookings.start", {
        "booking_id": booking["booking_id"],
    }, worker_token))
    _data(_dispatch(dispatcher, "worker.bookings.complete", {
        "booking_id": booking["booking_id"],
    }, worker_token))
    rated = _data(_dispatch(dispatcher, "customer.ratings.create", {
        "booking_id": booking["booking_id"],
        "rating": 5,
        "review": "Excellent service",
    }, customer_token))
    after = float(rated["trust_score"])
    assert after > before


def test_ac07_admin_approves_worker_resolves_complaint_and_reads_dashboard(acceptance_env):
    """AC-07: administrator verification, complaint resolution and dashboard actions work."""
    dispatcher = acceptance_env["dispatcher"]
    db_path = acceptance_env["db_path"]
    category_id = acceptance_env["category_id"]
    area_id = acceptance_env["area_id"]
    admin_id, admin_token = _admin_login(db_path, dispatcher)

    pending_worker, _ = _register_worker(
        dispatcher, category_id, area_id,
        phone="03033330001", cnic="3520212345701", name="Pending for Admin",
    )
    worker_id = int(pending_worker["user_id"])
    approved = _data(_dispatch(dispatcher, "admin.workers.approve", {
        "worker_user_id": worker_id,
        "reason": "Acceptance test verification",
    }, admin_token))
    assert approved["verification_status"] == "Approved"

    approved_worker_id = _create_approved_worker(db_path, category_id, area_id, 13)
    _, worker_token = _login_worker(dispatcher, "03070000013")
    _, customer_token = _register_customer(dispatcher, phone="03011110002", name="Complaint Customer")
    booking = _create_booking(
        dispatcher, customer_token, approved_worker_id, category_id, area_id
    )
    _data(_dispatch(dispatcher, "worker.bookings.accept", {
        "booking_id": booking["booking_id"],
    }, worker_token))
    _data(_dispatch(dispatcher, "worker.bookings.start", {
        "booking_id": booking["booking_id"],
    }, worker_token))
    _data(_dispatch(dispatcher, "worker.bookings.complete", {
        "booking_id": booking["booking_id"],
    }, worker_token))
    complaint = _data(_dispatch(dispatcher, "customer.complaints.create", {
        "booking_id": booking["booking_id"],
        "description": "Please review this completed repair.",
    }, customer_token))
    resolved = _data(_dispatch(dispatcher, "admin.complaints.resolve", {
        "complaint_id": complaint["complaint_id"],
        "decision": "NotUpheld",
        "resolution_note": "Reviewed during acceptance test",
    }, admin_token))
    assert resolved["status"] == "Resolved"
    assert resolved["decision"] == "NotUpheld"

    summary = _data(_dispatch(dispatcher, "admin.dashboard.summary", {}, admin_token))
    assert isinstance(summary["users_by_role"], dict)
    assert isinstance(summary["bookings_by_status"], dict)
    assert isinstance(summary["complaints_by_status"], dict)
    assert admin_id > 0


def test_ac08_roman_urdu_worker_ui_copy_is_present(acceptance_env):
    """AC-08: worker UI contains the required Roman Urdu onboarding and booking copy."""
    worker_dir = (
        acceptance_env["project_dir"]
        / "android_app" / "lib" / "features" / "worker"
    )
    dart_files = list(worker_dir.glob("*.dart"))
    assert dart_files, f"Worker Flutter screens were not found at {worker_dir}"
    combined = "\n".join(path.read_text(encoding="utf-8") for path in dart_files)
    assert "Tasdeeq" in combined
    assert "Meri Bookings" in combined


def test_ac09_password_hashes_are_salted_and_not_plaintext(acceptance_env):
    """AC-09: equal passwords produce distinct stored password hashes."""
    dispatcher = acceptance_env["dispatcher"]
    db_path = acceptance_env["db_path"]
    _register_customer(dispatcher, phone="03011110003", name="Hash Customer One")
    _register_customer(dispatcher, phone="03011110004", name="Hash Customer Two")
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            "SELECT password_hash FROM users WHERE phone IN (?, ?) ORDER BY phone",
            ("03011110003", "03011110004"),
        ).fetchall()
    finally:
        conn.close()
    assert len(rows) == 2
    hashes = [str(row["password_hash"]) for row in rows]
    assert all(value != PASSWORD for value in hashes)
    assert hashes[0] != hashes[1]


def test_ac10_customer_worker_search_never_exposes_private_fields(acceptance_env):
    """AC-10: customer-facing worker search omits CNIC, phone and password hash."""
    dispatcher = acceptance_env["dispatcher"]
    db_path = acceptance_env["db_path"]
    category_id = acceptance_env["category_id"]
    area_id = acceptance_env["area_id"]
    _create_approved_worker(db_path, category_id, area_id, 20)
    _, customer_token = _register_customer(dispatcher)
    result = _data(_dispatch(dispatcher, "customer.workers.search", {
        "category_id": category_id, "area_id": area_id, "limit": 20,
    }, customer_token))
    assert result["workers"]
    for worker in result["workers"]:
        assert not ({"cnic", "phone", "password_hash"} & set(worker))
