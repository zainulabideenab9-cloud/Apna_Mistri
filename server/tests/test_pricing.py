"""Pricing model and synthetic-data tests using the real reference seed files."""
from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.pricing.data_loader import CATEGORY_ORDER
from app.pricing.generate_synthetic_survey import generate_rows
from app.pricing.predict import PricePredictor, estimate_price_range
from app.pricing.range_calculator import price_range
from app.pricing.train_model import train_price_model
from app.protocol.errors import ProtocolError


@pytest.fixture
def seeded_db(tmp_path):
    project_seed = Path(__file__).resolve().parents[1] / "data" / "seed"
    seed_dir = tmp_path / "seed"
    seed_dir.mkdir()
    for filename in ("job_categories.csv", "lahore_areas.csv"):
        shutil.copy2(project_seed / filename, seed_dir / filename)
    db_path = tmp_path / "pricing.sqlite3"
    initialize_schema(db_path)
    seed_database(db_path, seed_dir)
    return db_path


def _insert_synthetic(db_path):
    conn = get_connection(db_path)
    try:
        areas = [dict(row) for row in conn.execute(
            "SELECT area_id, latitude, longitude FROM areas WHERE is_active=1"
        ).fetchall()]
        generated = generate_rows(areas)
        conn.executemany(
            """
            INSERT INTO survey_rates (
                category_id, area_id, service_description, quoted_price_pkr,
                survey_date, source_type, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    row["category_id"], row["area_id"], row["service_description"],
                    row["quoted_price_pkr"], row["survey_date"],
                    row["source_type"], row["notes"],
                )
                for row in generated
            ],
        )
        conn.commit()
        first_area = areas[0]["area_id"]
        return generated, first_area
    finally:
        conn.close()


def test_train_and_reload_predictor(seeded_db, tmp_path):
    generated, _ = _insert_synthetic(seeded_db)
    assert all(row["source_type"] == "synthetic_dev" for row in generated)
    model_path = tmp_path / "model.pkl"
    summary = train_price_model(seeded_db, model_path)
    assert summary["mae_pkr"] >= 0
    assert model_path.exists()
    predictor = PricePredictor(model_path)
    assert predictor.predict([1, 0, 0, 0, 0, 0, 0, 31.52, 74.35]) > 0


def test_all_category_ranges_and_invalid_values(seeded_db, tmp_path):
    _, first_area = _insert_synthetic(seeded_db)
    model_path = tmp_path / "model.pkl"
    train_price_model(seeded_db, model_path)
    predictor = PricePredictor(model_path)
    for category in CATEGORY_ORDER:
        result = estimate_price_range(category, first_area, seeded_db, predictor)
        assert result["estimated_min_pkr"] >= 300
        assert result["estimated_min_pkr"] <= result["estimated_max_pkr"]
    with pytest.raises(ProtocolError):
        estimate_price_range("bad", first_area, seeded_db, predictor)
    with pytest.raises(ProtocolError):
        estimate_price_range("electrician", "missing", seeded_db, predictor)
    with pytest.raises(ProtocolError):
        PricePredictor(tmp_path / "missing.pkl").predict([0] * 9)
    for invalid in (0, -5):
        with pytest.raises(ProtocolError):
            price_range(invalid)


def test_generated_rows_have_exact_synthetic_metadata():
    rows = generate_rows([{"area_id": "sample", "latitude": 31.52, "longitude": 74.35}])
    assert len(rows) == 21
    assert all(row["source_type"] == "synthetic_dev" for row in rows)
    assert all(row["service_description"] == "Synthetic dev observation" for row in rows)
    assert all(row["survey_date"] == "2026-12-03" for row in rows)
    assert all(row["quoted_price_pkr"] > 0 for row in rows)
    assert all(row["notes"] == "Synthetic development data — not a real market survey" for row in rows)
