"""Loading and preparing survey-price training data."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Iterable

from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError

CATEGORY_ORDER = (
    "electrician", "plumber", "ac_technician", "motor_mechanic",
    "carpenter", "painter", "general_technician",
)
LAHORE_CENTER = (31.5204, 74.3587)


def load_survey_rows(db_path: str | Path | None = None) -> list[dict[str, Any]]:
    """Load survey rows with area coordinates; null areas use Lahore's center."""
    conn = get_connection(db_path or DB_PATH)
    try:
        rows = conn.execute("""
            SELECT sr.category_id, sr.area_id, sr.quoted_price_pkr,
                   sr.source_type, sr.notes, sr.service_description, sr.survey_date,
                   COALESCE(a.latitude, ?) AS latitude,
                   COALESCE(a.longitude, ?) AS longitude
            FROM survey_rates sr LEFT JOIN areas a ON a.area_id = sr.area_id
        """, (LAHORE_CENTER[0], LAHORE_CENTER[1])).fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()


def build_feature_matrix(rows: Iterable[dict[str, Any]]) -> tuple[list[list[float]], list[float]]:
    """Build seven category one-hot features plus latitude and longitude."""
    features: list[list[float]] = []
    targets: list[float] = []
    for row in rows:
        category = row.get("category_id")
        try:
            price = float(row.get("quoted_price_pkr"))
            lat, lon = float(row["latitude"]), float(row["longitude"])
        except (TypeError, ValueError, KeyError):
            continue
        if category not in CATEGORY_ORDER or price <= 0:
            continue
        features.append([1.0 if category == item else 0.0 for item in CATEGORY_ORDER] + [lat, lon])
        targets.append(price)
    return features, targets


def feature_vector(category_id: str, latitude: float, longitude: float) -> list[float]:
    """Create a prediction vector or raise INVALID_CATEGORY."""
    if category_id not in CATEGORY_ORDER:
        raise ProtocolError("INVALID_CATEGORY", "Unknown service category.", status=404)
    return [1.0 if category_id == item else 0.0 for item in CATEGORY_ORDER] + [float(latitude), float(longitude)]
