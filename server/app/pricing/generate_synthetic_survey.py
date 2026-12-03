"""Deterministic synthetic development survey generator.

Synthetic observations are development fixtures, not real market quotations.
"""
from __future__ import annotations

import csv
import random
from pathlib import Path
from typing import Any, Iterable

from app.config import SEED_DIR
from app.pricing.data_loader import CATEGORY_ORDER, LAHORE_CENTER

BASE_PRICES = {
    "electrician": 1500, "plumber": 1800, "ac_technician": 3500,
    "motor_mechanic": 2500, "carpenter": 2200, "painter": 2000,
    "general_technician": 1200,
}
SURVEY_DATE = "2026-12-03"
SERVICE_DESCRIPTION = "Synthetic dev observation"
SYNTHETIC_NOTE = "Synthetic development data — not a real market survey"
CSV_FIELDS = (
    "category_id", "area_id", "service_description", "quoted_price_pkr",
    "survey_date", "source_type", "notes",
)


def _area_multiplier(latitude: float, longitude: float) -> float:
    """Return a bounded multiplier based on distance from Lahore center."""
    from app.matching.kdtree_index import haversine_km
    distance = haversine_km(*LAHORE_CENTER, latitude, longitude)
    return max(0.9, min(1.2, 0.9 + distance / 45.0))


def generate_rows(area_rows: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    """Generate three deterministic synthetic observations per category and area."""
    rng = random.Random(42)
    result: list[dict[str, Any]] = []
    for area in area_rows:
        area_id = area.get("area_id")
        try:
            lat, lon = float(area["latitude"]), float(area["longitude"])
        except (TypeError, ValueError, KeyError):
            continue
        multiplier = _area_multiplier(lat, lon)
        for category in CATEGORY_ORDER:
            for _sample in range(3):
                noisy = BASE_PRICES[category] * multiplier * rng.uniform(0.85, 1.15)
                price = max(300, int(round(noisy / 50) * 50))
                result.append({
                    "category_id": category,
                    "area_id": area_id,
                    "service_description": SERVICE_DESCRIPTION,
                    "quoted_price_pkr": price,
                    "survey_date": SURVEY_DATE,
                    "source_type": "synthetic_dev",
                    "notes": SYNTHETIC_NOTE,
                })
    return result


def write_csv(path: str | Path, rows: Iterable[dict[str, Any]]) -> None:
    """Write generated rows as UTF-8 CSV with the exact survey seed columns."""
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    """Read lahore_areas.csv and write survey_rates.csv in configured SEED_DIR."""
    with (SEED_DIR / "lahore_areas.csv").open(newline="", encoding="utf-8-sig") as handle:
        areas = list(csv.DictReader(handle))
    rows = generate_rows(areas)
    write_csv(SEED_DIR / "survey_rates.csv", rows)
    print(f"Wrote {len(rows)} clearly labelled synthetic rows to {SEED_DIR / 'survey_rates.csv'}")


if __name__ == "__main__":
    main()
