"""Thread-safe in-process event broadcasting for connected TCP clients."""
from __future__ import annotations

import threading
from typing import Any, Callable


EventCallback = Callable[[dict[str, Any]], Any]


class EventBroadcaster:
    """Publish event dictionaries to subscribers, pruning failing callbacks."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._subscribers: dict[int, EventCallback] = {}
        self._next_id = 1

    def subscribe(self, callback: EventCallback) -> Callable[[], None]:
        """Register a callback and return an idempotent unsubscribe function."""
        if not callable(callback):
            raise TypeError("callback must be callable")
        with self._lock:
            subscriber_id = self._next_id
            self._next_id += 1
            self._subscribers[subscriber_id] = callback

        def unsubscribe() -> None:
            with self._lock:
                self._subscribers.pop(subscriber_id, None)

        return unsubscribe

    def publish(self, event: dict[str, Any]) -> int:
        """Deliver a shallow event copy; remove callbacks that raise."""
        with self._lock:
            subscribers = list(self._subscribers.items())
        delivered = 0
        failed: list[int] = []
        for subscriber_id, callback in subscribers:
            try:
                callback(dict(event))
                delivered += 1
            except Exception:
                failed.append(subscriber_id)
        if failed:
            with self._lock:
                for subscriber_id in failed:
                    self._subscribers.pop(subscriber_id, None)
        return delivered


def availability_changed_event(
    worker_user_id: int, availability: str, reason: str
) -> dict[str, Any]:
    """Build the public worker-availability event envelope."""
    return {
        "type": "event",
        "event": "availability.changed",
        "data": {
            "worker_user_id": worker_user_id,
            "availability": availability,
            "reason": reason,
        },
    }


def booking_event(event_name: str, booking: dict[str, Any]) -> dict[str, Any]:
    """Build a privacy-safe booking lifecycle event."""
    return {
        "type": "event",
        "event": event_name,
        "data": {
            "booking_id": booking["booking_id"],
            "customer_user_id": booking["customer_user_id"],
            "worker_user_id": booking["worker_user_id"],
            "status": booking["status"],
        },
    }
