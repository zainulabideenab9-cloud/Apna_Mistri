"""Structured protocol/application errors."""

from __future__ import annotations


class ProtocolError(Exception):
    """An error that can safely be returned to a TCP client."""

    def __init__(self, code: str, message: str, *, status: int = 400) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "message": self.message,
            "status": self.status,
        }


def error_response(
    request_id: str | None,
    code: str,
    message: str,
    *,
    status: int = 400,
) -> dict:
    return {
        "request_id": request_id,
        "success": False,
        "data": None,
        "error": {
            "code": code,
            "message": message,
            "status": status,
        },
    }


def success_response(request_id: str | None, data: object = None) -> dict:
    return {
        "request_id": request_id,
        "success": True,
        "data": data,
        "error": None,
    }
