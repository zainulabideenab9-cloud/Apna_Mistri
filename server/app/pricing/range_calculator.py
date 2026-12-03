"""Convert a point prediction into a transparent indicative price band."""
from __future__ import annotations

import math

from app.protocol.errors import ProtocolError


def _nearest_50(value: float) -> int:
    return int(math.floor(value / 50.0 + 0.5) * 50)


def price_range(predicted_pkr: float) -> tuple[int, int]:
    """Return an approximately ±15% band rounded to PKR 50 increments."""
    try:
        value = float(predicted_pkr)
    except (TypeError, ValueError) as exc:
        raise ProtocolError("INVALID_PREDICTION", "Prediction must be a positive finite number.", status=500) from exc
    if not math.isfinite(value) or value <= 0:
        raise ProtocolError("INVALID_PREDICTION", "Prediction must be a positive finite number.", status=500)
    low = max(300, _nearest_50(value * 0.85))
    high = _nearest_50(value * 1.15)
    if high < low + 50:
        high = low + 50
    return low, high
