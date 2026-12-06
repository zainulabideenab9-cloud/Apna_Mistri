"""Authentication and safe public profile services."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from .. import config
from ..database.connection import get_connection, initialize_schema
from ..protocol.errors import ProtocolError
from ..security.passwords import hash_password, verify_password
from ..security.validation import (
    normalize_phone,
    validate_cnic,
    validate_name,
    validate_optional_text,
    validate_password,
    validate_public_role,
)


class AuthService:
    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path is not None else config.DB_PATH
        initialize_schema(self.db_path)

    def register_user(
        self,
        *,
        name: object,
        phone: object,
        password: object,
        role: object,
        cnic: object = None,
        service_category_id: object = None,
        area_id: object = None,
        experience: object = None,
    ) -> dict[str, Any]:
        """Register only public customer/worker accounts.

        CNIC is accepted only for workers and is inserted only into worker_profiles.
        The returned object never contains CNIC or password/hash values.
        """
        clean_name = validate_name(name)
        clean_phone = normalize_phone(phone)
        clean_password = validate_password(password)
        clean_role = validate_public_role(role)

        clean_cnic = validate_cnic(cnic) if clean_role == "worker" else None
        if clean_role == "customer" and cnic is not None:
            raise ProtocolError("UNEXPECTED_CNIC", "Customer registration must not include a CNIC.")

        category_id = validate_optional_text(service_category_id, "service_category_id", 80)
        clean_area_id = validate_optional_text(area_id, "area_id", 80)
        clean_experience = validate_optional_text(experience, "experience", 1000)

        if clean_role == "worker" and category_id is not None:
            with get_connection(self.db_path) as connection:
                category = connection.execute(
                    "SELECT category_id FROM job_categories WHERE category_id = ? AND is_active = 1",
                    (category_id,),
                ).fetchone()
                if category is None:
                    raise ProtocolError("INVALID_CATEGORY", "Selected service category does not exist.")

                if clean_area_id is not None:
                    area = connection.execute(
                        "SELECT area_id FROM areas WHERE area_id = ? AND is_active = 1",
                        (clean_area_id,),
                    ).fetchone()
                    if area is None:
                        raise ProtocolError("INVALID_AREA", "Selected Lahore area does not exist.")

        password_hash = hash_password(clean_password)

        try:
            with get_connection(self.db_path) as connection:
                cursor = connection.execute(
                    """
                    INSERT INTO users (name, phone, password_hash, role)
                    VALUES (?, ?, ?, ?)
                    """,
                    (clean_name, clean_phone, password_hash, clean_role),
                )
                user_id = int(cursor.lastrowid)

                if clean_role == "worker":
                    connection.execute(
                        """
                        INSERT INTO worker_profiles
                            (user_id, cnic, service_category_id, area_id, experience,
                             verification_status, trust_score, availability)
                        VALUES (?, ?, ?, ?, ?, 'Pending', 50.0, 'Available')
                        """,
                        (user_id, clean_cnic, category_id, clean_area_id, clean_experience),
                    )

                connection.execute(
                    """
                    INSERT INTO event_logs
                        (actor_user_id, event_type, entity_type, entity_id, event_data_json)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        "auth.registration",
                        "user",
                        str(user_id),
                        '{"role":"' + clean_role + '"}',
                    ),
                )
        except sqlite3.IntegrityError as exc:
            message = str(exc).lower()
            if "users.phone" in message or "unique constraint failed: users.phone" in message:
                raise ProtocolError("PHONE_ALREADY_REGISTERED", "This phone number is already registered.", status=409) from exc
            if "worker_profiles.cnic" in message or "unique constraint failed: worker_profiles.cnic" in message:
                raise ProtocolError("CNIC_ALREADY_REGISTERED", "This CNIC is already registered.", status=409) from exc
            if "foreign key" in message:
                raise ProtocolError("INVALID_REFERENCE", "Selected category or area is invalid.") from exc
            raise ProtocolError("REGISTRATION_FAILED", "Account could not be registered.", status=409) from exc

        result = {
            "user_id": user_id,
            "name": clean_name,
            "phone": clean_phone,
            "role": clean_role,
        }
        if clean_role == "worker":
            result["verification_status"] = "Pending"
        return result

    def authenticate(self, *, phone: object, password: object) -> dict[str, Any]:
        clean_phone = normalize_phone(phone)
        if not isinstance(password, str) or not password:
            raise ProtocolError("INVALID_CREDENTIALS", "Phone number or password is incorrect.", status=401)

        with get_connection(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT user_id, name, phone, password_hash, role, is_active
                FROM users
                WHERE phone = ?
                """,
                (clean_phone,),
            ).fetchone()

        if row is None or row["is_active"] != 1 or not verify_password(password, row["password_hash"]):
            raise ProtocolError("INVALID_CREDENTIALS", "Phone number or password is incorrect.", status=401)

        result: dict[str, Any] = {
            "user_id": row["user_id"],
            "name": row["name"],
            "phone": row["phone"],
            "role": row["role"],
        }

        if row["role"] == "worker":
            with get_connection(self.db_path) as connection:
                profile = connection.execute(
                    """
                    SELECT verification_status, trust_score, availability
                    FROM worker_profiles
                    WHERE user_id = ?
                    """,
                    (row["user_id"],),
                ).fetchone()
            if profile is not None:
                result.update(
                    {
                        "verification_status": profile["verification_status"],
                        "trust_score": profile["trust_score"],
                        "availability": profile["availability"],
                    }
                )
        return result

    def get_worker_public_profile(self, worker_user_id: int) -> dict[str, Any] | None:
        """Return a customer-safe profile for approved workers only.

        CNIC is deliberately not selected, serialized or returned by this query.
        """
        with get_connection(self.db_path) as connection:
            row = connection.execute(
                """
                SELECT
                    u.user_id,
                    u.name,
                    w.service_category_id,
                    jc.category_name,
                    w.area_id,
                    a.area_name,
                    w.verification_status,
                    w.trust_score,
                    w.availability
                FROM users AS u
                JOIN worker_profiles AS w ON w.user_id = u.user_id
                LEFT JOIN job_categories AS jc ON jc.category_id = w.service_category_id
                LEFT JOIN areas AS a ON a.area_id = w.area_id
                WHERE u.user_id = ?
                  AND u.role = 'worker'
                  AND u.is_active = 1
                  AND w.verification_status = 'Approved'
                """,
                (worker_user_id,),
            ).fetchone()

        if row is None:
            return None
        return dict(row)

    def list_areas(self) -> list[dict[str, Any]]:
        with get_connection(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT area_id, area_name, latitude, longitude, neighbor_area_ids, is_active
                FROM areas WHERE is_active = 1 ORDER BY area_name
                """
            ).fetchall()
        return [dict(row) for row in rows]

    def list_categories(self) -> list[dict[str, Any]]:
        with get_connection(self.db_path) as connection:
            rows = connection.execute(
                """
                SELECT category_id, category_name, is_active
                FROM job_categories WHERE is_active = 1 ORDER BY category_name
                """
            ).fetchall()
        return [dict(row) for row in rows]
