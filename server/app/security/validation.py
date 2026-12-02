"""Input validation and normalization for authentication and profiles."""

from __future__ import annotations

import re

from ..protocol.errors import ProtocolError

PHONE_RE = re.compile(r"^\+?[0-9]{7,15}$")
CNIC_RE = re.compile(r"^[0-9]{13}$")
ALLOWED_PUBLIC_ROLES = {"customer", "worker"}


def validate_name(name: object) -> str:
    if not isinstance(name, str):
        raise ProtocolError("VALIDATION_ERROR", "Name is required.")
    value = " ".join(name.split())
    if not 2 <= len(value) <= 100:
        raise ProtocolError("VALIDATION_ERROR", "Name must contain between 2 and 100 characters.")
    return value


def normalize_phone(phone: object) -> str:
    if not isinstance(phone, str):
        raise ProtocolError("VALIDATION_ERROR", "Phone number is required.")
    value = phone.strip().replace(" ", "").replace("-", "")
    if not PHONE_RE.fullmatch(value):
        raise ProtocolError("INVALID_PHONE", "Phone number must contain 7 to 15 digits and may start with +.")
    return value


def validate_cnic(cnic: object) -> str:
    if not isinstance(cnic, str):
        raise ProtocolError("INVALID_CNIC", "CNIC must contain exactly 13 digits.")
    value = cnic.strip()
    if not CNIC_RE.fullmatch(value):
        raise ProtocolError("INVALID_CNIC", "CNIC must contain exactly 13 digits.")
    return value


def validate_password(password: object) -> str:
    if not isinstance(password, str) or len(password) < 8 or len(password) > 128:
        raise ProtocolError("INVALID_PASSWORD", "Password must contain 8 to 128 characters.")
    if not password.strip():
        raise ProtocolError("INVALID_PASSWORD", "Password cannot be blank.")
    return password


def validate_public_role(role: object) -> str:
    if not isinstance(role, str):
        raise ProtocolError("INVALID_ROLE", "A public registration role is required.")
    normalized = role.strip().lower()
    if normalized not in ALLOWED_PUBLIC_ROLES:
        raise ProtocolError(
            "ROLE_NOT_ALLOWED",
            "Public registration is available only for customer and worker accounts.",
            status=403,
        )
    return normalized


def validate_optional_text(value: object, field_name: str, max_length: int = 500) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ProtocolError("VALIDATION_ERROR", f"{field_name} must be text.")
    cleaned = value.strip()
    if len(cleaned) > max_length:
        raise ProtocolError("VALIDATION_ERROR", f"{field_name} is too long.")
    return cleaned or None
