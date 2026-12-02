"""Newline-delimited JSON helpers for the TCP protocol."""

from __future__ import annotations

import json
from typing import Any

from .errors import ProtocolError


def encode_message(message: dict[str, Any]) -> bytes:
    """Encode one JSON object and its newline delimiter."""
    if not isinstance(message, dict):
        raise ProtocolError("INVALID_MESSAGE", "Each message must be a JSON object.")
    try:
        encoded = json.dumps(
            message,
            ensure_ascii=False,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        raise ProtocolError("INVALID_MESSAGE", "Message cannot be encoded as JSON.") from exc
    return encoded + b"\n"


def decode_line(line: bytes, *, max_bytes: int = 65536) -> dict[str, Any]:
    """Decode one complete newline-delimited JSON object."""
    if not isinstance(line, bytes):
        raise ProtocolError("INVALID_MESSAGE", "Incoming message must be bytes.")

    if len(line) > max_bytes:
        raise ProtocolError("MESSAGE_TOO_LARGE", "Message exceeds the configured size limit.", status=413)

    if not line.endswith(b"\n"):
        raise ProtocolError("INCOMPLETE_MESSAGE", "NDJSON message must end with a newline.")

    raw = line[:-1]
    if raw.endswith(b"\r"):
        raw = raw[:-1]

    if not raw:
        raise ProtocolError("EMPTY_MESSAGE", "Empty messages are not allowed.")

    try:
        decoded = json.loads(raw.decode("utf-8"))
    except UnicodeDecodeError as exc:
        raise ProtocolError("INVALID_ENCODING", "Messages must use UTF-8 encoding.") from exc
    except json.JSONDecodeError as exc:
        raise ProtocolError("INVALID_JSON", "Message is not valid JSON.") from exc

    if not isinstance(decoded, dict):
        raise ProtocolError("INVALID_MESSAGE", "Each NDJSON line must contain a JSON object.")

    return decoded
