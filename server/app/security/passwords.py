"""PBKDF2-SHA256 password hashing and verification."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

from .. import config

ALGORITHM = "pbkdf2_sha256"


def hash_password(password: str, *, iterations: int | None = None) -> str:
    """Return a salted PBKDF2 hash string; never persist the raw password."""
    if not isinstance(password, str) or not password:
        raise ValueError("Password must be a non-empty string.")

    rounds = iterations if iterations is not None else config.PBKDF2_ITERATIONS
    if rounds < 100_000:
        raise ValueError("PBKDF2 iteration count must be at least 100000.")

    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds)
    salt_b64 = base64.urlsafe_b64encode(salt).decode("ascii")
    digest_b64 = base64.urlsafe_b64encode(digest).decode("ascii")
    return f"{ALGORITHM}${rounds}${salt_b64}${digest_b64}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Constant-time verification of a stored PBKDF2 hash."""
    if not isinstance(password, str) or not isinstance(stored_hash, str):
        return False

    try:
        algorithm, rounds_text, salt_b64, expected_b64 = stored_hash.split("$", 3)
        if algorithm != ALGORITHM:
            return False
        rounds = int(rounds_text)
        if rounds < 100_000:
            return False
        salt = base64.urlsafe_b64decode(salt_b64.encode("ascii"))
        expected = base64.urlsafe_b64decode(expected_b64.encode("ascii"))
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, rounds)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, UnicodeEncodeError):
        return False
