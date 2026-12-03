"""Request validation, authentication-session handling and action dispatch."""

from __future__ import annotations

import secrets
import threading
from typing import Any, Callable

from .. import config
from ..services.auth_service import AuthService
from ..services.pricing_service import PricingService
from ..services.worker_search_service import WorkerSearchService
from .errors import ProtocolError, error_response, success_response


class Dispatcher:
    """Dispatch validated protocol actions to application services.

    Sessions are intentionally in-memory for this initial backend chunk.
    A server restart invalidates all issued tokens.
    """

    def __init__(
        self,
        auth_service: AuthService | None = None,
        worker_search_service: WorkerSearchService | None = None,
        pricing_service: PricingService | None = None,
    ) -> None:
        self.auth_service = auth_service or AuthService(config.DB_PATH)
        db_path = getattr(self.auth_service, "db_path", config.DB_PATH)
        self.worker_search_service = worker_search_service or WorkerSearchService(db_path)
        self.pricing_service = pricing_service or PricingService(db_path)
        self._sessions: dict[str, dict[str, Any]] = {}
        self._session_lock = threading.Lock()
        self._handlers: dict[str, Callable[[dict[str, Any], dict[str, Any] | None], Any]] = {
            "system.ping": self._ping,
            "auth.register": self._register,
            "auth.login": self._login,
            "auth.logout": self._logout,
            "areas.list": self._areas_list,
            "categories.list": self._categories_list,
            "customer.workers.search": self._workers_search,
            "customer.pricing.estimate": self._pricing_estimate,
        }

    @staticmethod
    def _validate_request(request: object) -> tuple[str | None, str, dict[str, Any]]:
        if not isinstance(request, dict):
            raise ProtocolError("INVALID_REQUEST", "Request must be a JSON object.")

        request_id = request.get("request_id")
        if request_id is not None and (
            not isinstance(request_id, str) or len(request_id) > 100
        ):
            raise ProtocolError("INVALID_REQUEST_ID", "request_id must be a string of at most 100 characters.")

        action = request.get("action")
        if not isinstance(action, str) or not action or len(action) > 100:
            raise ProtocolError("INVALID_ACTION", "A valid action is required.")

        payload = request.get("payload", {})
        if not isinstance(payload, dict):
            raise ProtocolError("INVALID_PAYLOAD", "payload must be a JSON object.")

        return request_id, action, payload

    def dispatch(self, request: object) -> dict[str, Any]:
        request_id: str | None = None
        try:
            request_id, action, payload = self._validate_request(request)
            session = self._session_for(payload.get("token")) if action != "auth.login" else None
            self._enforce_action_role(action, session)

            handler = self._handlers.get(action)
            if handler is None:
                raise ProtocolError("UNKNOWN_ACTION", "The requested action is not supported.", status=404)

            result = handler(payload, session)
            return success_response(request_id, result)
        except ProtocolError as exc:
            return error_response(request_id, exc.code, exc.message, status=exc.status)
        except Exception:
            # Never send exception details, SQL text, hashes or stack traces to clients.
            return error_response(
                request_id,
                "INTERNAL_ERROR",
                "The server could not complete the request.",
                status=500,
            )

    def _session_for(self, token: object) -> dict[str, Any] | None:
        if token is None:
            return None
        if not isinstance(token, str) or not token:
            raise ProtocolError("INVALID_TOKEN", "Authentication token is invalid.", status=401)
        with self._session_lock:
            session = self._sessions.get(token)
        if session is None:
            raise ProtocolError("INVALID_TOKEN", "Authentication token is invalid or expired.", status=401)
        return session

    @staticmethod
    def _enforce_action_role(action: str, session: dict[str, Any] | None) -> None:
        """Enforce role prefixes for protected action families."""
        required_role = None
        if action.startswith("admin."):
            required_role = "administrator"
        elif action.startswith("worker."):
            required_role = "worker"
        elif action.startswith("customer."):
            required_role = "customer"

        if required_role is None:
            return
        if session is None:
            raise ProtocolError("AUTHENTICATION_REQUIRED", "Please sign in first.", status=401)
        if session["role"] != required_role:
            raise ProtocolError("FORBIDDEN", "Your account role cannot perform this action.", status=403)

    @staticmethod
    def _ping(payload: dict[str, Any], session: dict[str, Any] | None) -> dict:
        return {"status": "ok"}

    def _register(self, payload: dict[str, Any], session: dict[str, Any] | None) -> dict:
        if "role" not in payload:
            raise ProtocolError("VALIDATION_ERROR", "role is required.")
        result = self.auth_service.register_user(
            name=payload.get("name"),
            phone=payload.get("phone"),
            password=payload.get("password"),
            role=payload.get("role"),
            cnic=payload.get("cnic"),
            service_category_id=payload.get("service_category_id"),
            area_id=payload.get("area_id"),
            experience=payload.get("experience"),
        )
        # AuthService deliberately returns no CNIC or password/hash fields.
        return result

    def _login(self, payload: dict[str, Any], session: dict[str, Any] | None) -> dict:
        result = self.auth_service.authenticate(
            phone=payload.get("phone"),
            password=payload.get("password"),
        )
        token = secrets.token_urlsafe(32)
        session_data = {
            "user_id": result["user_id"],
            "role": result["role"],
            "name": result["name"],
        }
        with self._session_lock:
            self._sessions[token] = session_data
        return {**result, "token": token}

    def _logout(self, payload: dict[str, Any], session: dict[str, Any] | None) -> dict:
        token = payload.get("token")
        if not isinstance(token, str):
            raise ProtocolError("INVALID_TOKEN", "Authentication token is required.", status=401)
        with self._session_lock:
            self._sessions.pop(token, None)
        return {"logged_out": True}

    def _areas_list(self, payload: dict[str, Any], session: dict[str, Any] | None) -> list[dict]:
        return self.auth_service.list_areas()

    def _categories_list(self, payload: dict[str, Any], session: dict[str, Any] | None) -> list[dict]:
        return self.auth_service.list_categories()

    def _workers_search(self, payload: dict[str, Any], session: dict[str, Any] | None) -> dict:
        return {"workers": self.worker_search_service.search_workers(
            category_id=payload.get("category_id"),
            area_id=payload.get("area_id"),
            limit=payload.get("limit", 20),
        )}

    def _pricing_estimate(self, payload: dict[str, Any], session: dict[str, Any] | None) -> dict:
        return self.pricing_service.estimate(
            category_id=payload.get("category_id"),
            area_id=payload.get("area_id"),
        )
