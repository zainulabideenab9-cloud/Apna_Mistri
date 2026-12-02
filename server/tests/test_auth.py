"""Authentication, validation, privacy and security tests."""

from __future__ import annotations

import sqlite3

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.protocol.dispatcher import Dispatcher
from app.protocol.errors import ProtocolError
from app.security.passwords import hash_password, verify_password
from app.security.validation import validate_cnic
from app.services.auth_service import AuthService


@pytest.fixture()
def app_env(tmp_path):
    db_path = tmp_path / "test_apna_mistri.sqlite3"
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    project_seed = __import__("pathlib").Path(__file__).resolve().parents[1] / "data" / "seed"
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        (seed_dir / filename).write_text(
            (project_seed / filename).read_text(encoding="utf-8"),
            encoding="utf-8",
        )
    initialize_schema(db_path)
    seed_database(db_path, seed_dir)
    return db_path, AuthService(db_path)


def test_duplicate_phone_registration_is_rejected(app_env):
    _, auth = app_env
    auth.register_user(
        name="Test Customer",
        phone="+923001112233",
        password="StrongPass123",
        role="customer",
    )

    with pytest.raises(ProtocolError) as error:
        auth.register_user(
            name="Another Customer",
            phone="+923001112233",
            password="AnotherPass123",
            role="customer",
        )

    assert error.value.code == "PHONE_ALREADY_REGISTERED"


@pytest.mark.parametrize(
    "cnic",
    ["123456789012", "12345678901234", "12345abcdefgh", "12345678901 3", "", None],
)
def test_invalid_cnic_is_rejected(cnic):
    with pytest.raises(ProtocolError) as error:
        validate_cnic(cnic)
    assert error.value.code == "INVALID_CNIC"


def test_valid_cnic_must_be_exactly_13_digits():
    assert validate_cnic("1234567890123") == "1234567890123"


def test_password_hashing_uses_salt_and_never_stores_plaintext(app_env):
    db_path, auth = app_env
    password = "StrongPass123"
    result = auth.register_user(
        name="Secure Worker",
        phone="+923001112244",
        password=password,
        role="worker",
        cnic="1234567890123",
        service_category_id="electrician",
        area_id="gulberg",
    )

    with get_connection(db_path) as connection:
        row = connection.execute(
            "SELECT password_hash FROM users WHERE user_id = ?",
            (result["user_id"],),
        ).fetchone()

    stored = row["password_hash"]
    assert stored.startswith("pbkdf2_sha256$")
    assert stored != password
    assert password not in stored
    assert verify_password(password, stored)
    assert not verify_password("WrongPassword123", stored)

    hash_a = hash_password(password, iterations=100_000)
    hash_b = hash_password(password, iterations=100_000)
    assert hash_a != hash_b  # Independent random salts.


def test_public_registration_rejects_administrator_role(app_env):
    _, auth = app_env
    with pytest.raises(ProtocolError) as error:
        auth.register_user(
            name="Admin Attempt",
            phone="+923001112255",
            password="StrongPass123",
            role="administrator",
        )
    assert error.value.code == "ROLE_NOT_ALLOWED"


def test_worker_registration_defaults_to_pending(app_env):
    db_path, auth = app_env
    result = auth.register_user(
        name="Pending Worker",
        phone="+923001112266",
        password="StrongPass123",
        role="worker",
        cnic="1234567890123",
        service_category_id="plumber",
        area_id="gulberg",
    )

    assert result["verification_status"] == "Pending"
    assert "cnic" not in result

    with get_connection(db_path) as connection:
        row = connection.execute(
            "SELECT verification_status, cnic FROM worker_profiles WHERE user_id = ?",
            (result["user_id"],),
        ).fetchone()

    assert row["verification_status"] == "Pending"
    assert row["cnic"] == "1234567890123"


def test_cnic_is_only_stored_in_worker_profiles(app_env):
    db_path, auth = app_env
    auth.register_user(
        name="Worker One",
        phone="+923001112277",
        password="StrongPass123",
        role="worker",
        cnic="1234567890123",
        service_category_id="electrician",
        area_id="gulberg",
    )

    with get_connection(db_path) as connection:
        user_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(users)").fetchall()
        }
        worker_columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(worker_profiles)").fetchall()
        }

    assert "cnic" not in user_columns
    assert "cnic" in worker_columns


def test_customer_facing_worker_profile_never_exposes_cnic(app_env):
    db_path, auth = app_env
    result = auth.register_user(
        name="Approved Worker",
        phone="+923001112288",
        password="StrongPass123",
        role="worker",
        cnic="1234567890123",
        service_category_id="electrician",
        area_id="gulberg",
    )

    # Pending workers are not visible to customers.
    assert auth.get_worker_public_profile(result["user_id"]) is None

    with get_connection(db_path) as connection:
        connection.execute(
            "UPDATE worker_profiles SET verification_status = 'Approved' WHERE user_id = ?",
            (result["user_id"],),
        )

    public_profile = auth.get_worker_public_profile(result["user_id"])
    assert public_profile is not None
    assert public_profile["name"] == "Approved Worker"
    assert "cnic" not in public_profile
    assert "password_hash" not in public_profile
    assert "phone" not in public_profile


def test_login_response_does_not_expose_hash_or_cnic(app_env):
    _, auth = app_env
    auth.register_user(
        name="Login Worker",
        phone="+923001112299",
        password="StrongPass123",
        role="worker",
        cnic="1234567890123",
        service_category_id="plumber",
        area_id="gulberg",
    )

    result = auth.authenticate(phone="+923001112299", password="StrongPass123")
    assert result["role"] == "worker"
    assert result["verification_status"] == "Pending"
    assert "password_hash" not in result
    assert "cnic" not in result


def test_dispatcher_rejects_public_admin_registration(app_env):
    _, auth = app_env
    dispatcher = Dispatcher(auth)
    response = dispatcher.dispatch(
        {
            "request_id": "test-1",
            "action": "auth.register",
            "payload": {
                "name": "Admin Attempt",
                "phone": "+923001113300",
                "password": "StrongPass123",
                "role": "administrator",
            },
        }
    )
    assert response["success"] is False
    assert response["error"]["code"] == "ROLE_NOT_ALLOWED"


def test_dispatcher_enforces_role_prefixes(app_env):
    _, auth = app_env
    dispatcher = Dispatcher(auth)

    customer = auth.register_user(
        name="Role Customer",
        phone="+923001113311",
        password="StrongPass123",
        role="customer",
    )
    login = dispatcher.dispatch(
        {
            "request_id": "login-1",
            "action": "auth.login",
            "payload": {"phone": "+923001113311", "password": "StrongPass123"},
        }
    )
    token = login["data"]["token"]

    denied = dispatcher.dispatch(
        {
            "request_id": "admin-1",
            "action": "admin.workers.verify",
            "payload": {"token": token},
        }
    )
    assert denied["success"] is False
    assert denied["error"]["code"] == "FORBIDDEN"

    # The admin action is not implemented in this chunk, but the server rejects
    # the customer role before looking up or invoking an admin handler.
    assert customer["role"] == "customer"


def test_database_has_exactly_ten_required_tables(app_env):
    db_path, _ = app_env
    expected = {
        "users", "worker_profiles", "areas", "job_categories", "bookings",
        "ratings", "complaints", "survey_rates", "subscriptions", "event_logs",
    }
    with get_connection(db_path) as connection:
        actual = {
            row["name"]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
            ).fetchall()
        }
    assert actual == expected
