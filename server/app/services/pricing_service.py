"""Application service for customer-facing price estimates."""
from __future__ import annotations

from pathlib import Path
from app.config import DB_PATH
from app.pricing.predict import PricePredictor, estimate_price_range
from app.protocol.errors import ProtocolError


class PricingService:
    """Validate pricing requests and delegate to the estimator."""

    def __init__(self, db_path: str | Path | None = None, model_path: str | Path | None = None):
        self.db_path = db_path or DB_PATH
        self.predictor = PricePredictor(model_path)

    def estimate(self, category_id: str, area_id: str) -> dict:
        """Estimate an indicative price band for a category and area."""
        if not isinstance(category_id, str) or not category_id.strip() or not isinstance(area_id, str) or not area_id.strip():
            raise ProtocolError("VALIDATION_ERROR", "category_id and area_id are required.")
        return estimate_price_range(category_id, area_id, self.db_path, self.predictor)
