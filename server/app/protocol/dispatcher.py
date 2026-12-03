"""Request validation, authentication sessions and application action dispatch."""
from __future__ import annotations

import logging
import secrets
import threading
from typing import Any, Callable

from .. import config
from ..services.auth_service import AuthService
from ..services.admin_service import AdminService
from ..services.event_log_service import EventLogService
from ..services.subscription_service import SubscriptionService
from ..services.weekly_summary_service import WeeklySummaryService
from ..services.availability_service import AvailabilityService
from ..services.booking_service import BookingService
from ..services.complaint_service import ComplaintService
from ..services.pricing_service import PricingService
from ..services.rating_service import RatingService
from ..services.trust_service import TrustService
from ..services.worker_search_service import WorkerSearchService
from .errors import ProtocolError, error_response, success_response
from .events import EventBroadcaster


logger = logging.getLogger(__name__)


class Dispatcher:
    """Dispatch validated requests; authentication sessions remain process-local."""

    def __init__(
        self,
        auth_service: AuthService | None = None,
        worker_search_service: WorkerSearchService | None = None,
        pricing_service: PricingService | None = None,
        booking_service: BookingService | None = None,
        availability_service: AvailabilityService | None = None,
        rating_service: RatingService | None = None,
        complaint_service: ComplaintService | None = None,
        broadcaster: EventBroadcaster | None = None,
        admin_service: AdminService | None = None,
        subscription_service: SubscriptionService | None = None,
        event_log_service: EventLogService | None = None,
        weekly_summary_service: WeeklySummaryService | None = None,
    ) -> None:
        self.auth_service = auth_service or AuthService(config.DB_PATH)
        db_path = getattr(self.auth_service, "db_path", config.DB_PATH)
        self.broadcaster = broadcaster or EventBroadcaster()
        self.worker_search_service = worker_search_service or WorkerSearchService(db_path)
        self.pricing_service = pricing_service or PricingService(db_path)
        self.booking_service = booking_service or BookingService(
            db_path, self.pricing_service, TrustService(db_path), self.broadcaster
        )
        self.availability_service = availability_service or AvailabilityService(
            db_path, self.broadcaster
        )
        trust_service = TrustService(db_path)
        self.rating_service = rating_service or RatingService(db_path, trust_service)
        self.complaint_service = complaint_service or ComplaintService(db_path, trust_service)
        self.admin_service = admin_service or AdminService(db_path)
        self.subscription_service = subscription_service or SubscriptionService(db_path)
        self.event_log_service = event_log_service or EventLogService(db_path)
        self.weekly_summary_service = weekly_summary_service or WeeklySummaryService(db_path)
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
            "customer.bookings.create": self._customer_booking_create,
            "customer.bookings.list": self._customer_booking_list,
            "customer.bookings.get": self._customer_booking_get,
            "customer.bookings.cancel": self._customer_booking_cancel,
            "customer.ratings.create": self._customer_rating_create,
            "customer.complaints.create": self._customer_complaint_create,
            "customer.complaints.list": self._customer_complaint_list,
            "worker.bookings.list": self._worker_booking_list,
            "worker.bookings.accept": self._worker_booking_accept,
            "worker.bookings.decline": self._worker_booking_decline,
            "worker.bookings.start": self._worker_booking_start,
            "worker.bookings.complete": self._worker_booking_complete,
            "worker.availability.set": self._worker_availability_set,
            "worker.availability.get": self._worker_availability_get,
            "admin.complaints.list": self._admin_complaints_list,
            "admin.complaints.resolve": self._admin_complaints_resolve,
            "admin.workers.list": self._admin_workers_list,
            "admin.workers.approve": self._admin_workers_approve,
            "admin.workers.reject": self._admin_workers_reject,
            "admin.dashboard.summary": self._admin_dashboard_summary,
            "admin.areas.upsert": self._admin_areas_upsert,
            "admin.areas.set_active": self._admin_areas_set_active,
            "admin.categories.update": self._admin_categories_update,
            "admin.model.retrain": self._admin_model_retrain,
            "admin.subscriptions.create": self._admin_subscriptions_create,
            "admin.subscriptions.update_status": self._admin_subscriptions_update_status,
            "admin.subscriptions.list": self._admin_subscriptions_list,
            "worker.subscriptions.list": self._worker_subscriptions_list,
            "worker.subscriptions.active": self._worker_subscriptions_active,
            "admin.events.list": self._admin_events_list,
            "admin.reports.weekly_summary": self._admin_weekly_summary,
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
            return success_response(request_id, handler(payload, session))
        except ProtocolError as exc:
            return error_response(request_id, exc.code, exc.message, status=exc.status)
        except Exception:
            # Keep exception details in server logs only; never expose them to clients.
            logger.exception("Unexpected error while dispatching request %r", request_id)
            return error_response(
                request_id, "INTERNAL_ERROR",
                "The server could not complete the request.", status=500,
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
    def _positive_id(value: object, field: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise ProtocolError("VALIDATION_ERROR", f"{field} must be a positive integer.")
        return value

    @staticmethod
    def _ping(payload: dict[str, Any], session: dict[str, Any] | None) -> dict:
        return {"status": "ok"}

    def _register(self, payload: dict[str, Any], session: dict[str, Any] | None) -> dict:
        if "role" not in payload:
            raise ProtocolError("VALIDATION_ERROR", "role is required.")
        return self.auth_service.register_user(
            name=payload.get("name"), phone=payload.get("phone"),
            password=payload.get("password"), role=payload.get("role"),
            cnic=payload.get("cnic"), service_category_id=payload.get("service_category_id"),
            area_id=payload.get("area_id"), experience=payload.get("experience"),
        )

    def _login(self, payload: dict[str, Any], session: dict[str, Any] | None) -> dict:
        result = self.auth_service.authenticate(
            phone=payload.get("phone"), password=payload.get("password")
        )
        token = secrets.token_urlsafe(32)
        with self._session_lock:
            self._sessions[token] = {
                "user_id": result["user_id"], "role": result["role"], "name": result["name"]
            }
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
            category_id=payload.get("category_id"), area_id=payload.get("area_id"),
            limit=payload.get("limit", 20),
        )}

    def _pricing_estimate(self, payload: dict[str, Any], session: dict[str, Any] | None) -> dict:
        return self.pricing_service.estimate(payload.get("category_id"), payload.get("area_id"))

    def _customer_booking_create(self, payload, session):
        return self.booking_service.create_booking(
            session["user_id"], self._positive_id(payload.get("worker_user_id"), "worker_user_id"),
            payload.get("category_id"), payload.get("area_id"), payload.get("job_description"),
        )

    def _customer_booking_list(self, payload, session):
        return self.booking_service.list_customer_bookings(session["user_id"])

    def _customer_booking_get(self, payload, session):
        return self.booking_service.get_booking(
            self._positive_id(payload.get("booking_id"), "booking_id"),
            session["user_id"], "customer",
        )

    def _customer_booking_cancel(self, payload, session):
        return self.booking_service.cancel_booking(
            session["user_id"], self._positive_id(payload.get("booking_id"), "booking_id")
        )

    def _customer_rating_create(self, payload, session):
        return self.rating_service.rate_booking(
            session["user_id"], self._positive_id(payload.get("booking_id"), "booking_id"),
            payload.get("rating"), payload.get("review"),
        )

    def _customer_complaint_create(self, payload, session):
        return self.complaint_service.create_complaint(
            session["user_id"], self._positive_id(payload.get("booking_id"), "booking_id"),
            payload.get("description"),
        )

    def _customer_complaint_list(self, payload, session):
        return self.complaint_service.list_customer_complaints(session["user_id"])

    def _worker_booking_list(self, payload, session):
        return self.booking_service.list_worker_bookings(session["user_id"], payload.get("status"))

    def _worker_booking_accept(self, payload, session):
        return self.booking_service.accept_booking(
            session["user_id"], self._positive_id(payload.get("booking_id"), "booking_id")
        )

    def _worker_booking_decline(self, payload, session):
        return self.booking_service.decline_booking(
            session["user_id"], self._positive_id(payload.get("booking_id"), "booking_id")
        )

    def _worker_booking_start(self, payload, session):
        return self.booking_service.start_booking(
            session["user_id"], self._positive_id(payload.get("booking_id"), "booking_id")
        )

    def _worker_booking_complete(self, payload, session):
        return self.booking_service.complete_booking(
            session["user_id"], self._positive_id(payload.get("booking_id"), "booking_id")
        )

    def _worker_availability_set(self, payload, session):
        return self.availability_service.set_availability(
            session["user_id"], payload.get("availability")
        )

    def _worker_availability_get(self, payload, session):
        return self.availability_service.get_availability(session["user_id"])

    def _admin_complaints_list(self, payload, session):
        return self.complaint_service.list_admin_complaints(payload.get("status"))

    def _admin_complaints_resolve(self, payload, session):
        return self.complaint_service.resolve_complaint(
            session["user_id"], self._positive_id(payload.get("complaint_id"), "complaint_id"),
            payload.get("decision"), payload.get("resolution_note"),
        )


    def _admin_workers_list(self, payload, session):
        return self.admin_service.list_workers(
            session["user_id"], payload.get("verification_status"), payload.get("limit", 50)
        )

    def _admin_workers_approve(self, payload, session):
        return self.admin_service.approve_worker(
            session["user_id"], self._positive_id(payload.get("worker_user_id"), "worker_user_id"),
            payload.get("reason"),
        )

    def _admin_workers_reject(self, payload, session):
        return self.admin_service.reject_worker(
            session["user_id"], self._positive_id(payload.get("worker_user_id"), "worker_user_id"),
            payload.get("reason"),
        )

    def _admin_dashboard_summary(self, payload, session):
        return self.admin_service.dashboard_summary(session["user_id"])

    def _admin_areas_upsert(self, payload, session):
        return self.admin_service.upsert_area(
            session["user_id"], payload.get("area_id"), payload.get("area_name"),
            payload.get("latitude"), payload.get("longitude"),
            payload.get("neighbor_area_ids", ""), payload.get("is_active", True),
        )

    def _admin_areas_set_active(self, payload, session):
        return self.admin_service.set_area_active(
            session["user_id"], payload.get("area_id"), payload.get("is_active")
        )

    def _admin_categories_update(self, payload, session):
        return self.admin_service.update_category(
            session["user_id"], payload.get("category_id"),
            payload.get("category_name"), payload.get("is_active"),
        )

    def _admin_model_retrain(self, payload, session):
        return self.admin_service.retrain_price_model(session["user_id"])

    def _admin_subscriptions_create(self, payload, session):
        return self.subscription_service.create_subscription(
            session["user_id"], self._positive_id(payload.get("worker_user_id"), "worker_user_id"),
            payload.get("plan_name"), payload.get("starts_at"), payload.get("expires_at"),
            payload.get("status", "Active"),
        )

    def _admin_subscriptions_update_status(self, payload, session):
        return self.subscription_service.update_subscription_status(
            session["user_id"], self._positive_id(payload.get("subscription_id"), "subscription_id"),
            payload.get("status"),
        )

    def _admin_subscriptions_list(self, payload, session):
        return self.subscription_service.list_admin_subscriptions(
            session["user_id"], payload.get("status")
        )

    def _worker_subscriptions_list(self, payload, session):
        return self.subscription_service.list_worker_subscriptions(session["user_id"])

    def _worker_subscriptions_active(self, payload, session):
        return self.subscription_service.get_active_subscription(session["user_id"])

    def _admin_events_list(self, payload, session):
        return self.event_log_service.list_events(
            session["user_id"], payload.get("event_type"), payload.get("limit", 50)
        )

    def _admin_weekly_summary(self, payload, session):
        return self.weekly_summary_service.weekly_summary(
            session["user_id"], payload.get("week_start")
        )
