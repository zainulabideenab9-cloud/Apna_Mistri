"""Lazy model loading and customer-facing price estimation."""
from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any

from app.config import DB_PATH, PRICE_MODEL_PATH
from app.database.connection import get_connection
from app.matching.area_graph import load_area_graph
from app.pricing.data_loader import feature_vector
from app.pricing.range_calculator import price_range
from app.protocol.errors import ProtocolError


class PricePredictor:
    """Load the persisted model only when prediction is first requested."""

    def __init__(self, model_path: str | Path | None = None):
        self.model_path = Path(model_path or PRICE_MODEL_PATH)
        self._model: Any = None

    def _load(self) -> Any:
        if self._model is None:
            try:
                with self.model_path.open("rb") as handle:
                    self._model = pickle.load(handle)
                if not hasattr(self._model, "predict"):
                    raise ValueError("Pickle does not contain a prediction model.")
            except Exception as exc:
                raise ProtocolError("MODEL_NOT_AVAILABLE", "Price model is missing or invalid.", status=503) from exc
        return self._model

    def predict(self, features: list[float]) -> float:
        """Predict one positive price in PKR."""
        try:
            value = float(self._load().predict([features])[0])
        except ProtocolError:
            raise
        except Exception as exc:
            raise ProtocolError("MODEL_NOT_AVAILABLE", "Price model could not produce a prediction.", status=503) from exc
        if value <= 0:
            raise ProtocolError("INVALID_PREDICTION", "Model returned a non-positive price.", status=500)
        return value


def estimate_price_range(category_id: str, area_id: str, db_path: str | Path | None = None,
                         predictor: PricePredictor | None = None) -> dict[str, Any]:
    """Validate category/area and return an indicative customer price range."""
    database = db_path or DB_PATH
    conn = get_connection(database)
    try:
        category = conn.execute(
            "SELECT category_id, category_name FROM job_categories WHERE category_id=? AND is_active=1",
            (category_id,)
        ).fetchone()
        if category is None:
            raise ProtocolError("INVALID_CATEGORY", "Category does not exist or is inactive.", status=404)
    finally:
        conn.close()
    graph = load_area_graph(database)
    latitude, longitude = graph.coordinates(area_id)
    model = predictor or PricePredictor()
    prediction = model.predict(feature_vector(category_id, latitude, longitude))
    low, high = price_range(prediction)
    area_conn = get_connection(database)
    try:
        area = area_conn.execute("SELECT area_name FROM areas WHERE area_id=? AND is_active=1", (area_id,)).fetchone()
    finally:
        area_conn.close()
    return {
        "category_id": category_id, "category_name": category["category_name"],
        "area_id": area_id, "area_name": area["area_name"],
        "estimated_min_pkr": low, "estimated_max_pkr": high,
        "currency": "PKR", "is_estimate": True,
    }
