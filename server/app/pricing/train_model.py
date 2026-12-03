"""Train and persist the marketplace price-estimation model."""
from __future__ import annotations

import pickle
from pathlib import Path
from typing import Any

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

from app.config import DB_PATH, PRICE_MODEL_PATH, SEED_DIR
from app.database.connection import get_connection, initialize_schema
from app.database.seed_db import seed_database
from app.pricing.data_loader import CATEGORY_ORDER, build_feature_matrix, load_survey_rows
from app.protocol.errors import ProtocolError


def train_price_model(db_path: str | Path | None = None, model_path: str | Path | None = None) -> dict[str, Any]:
    """Train/evaluate a forest, then retrain on all usable data and pickle it."""
    rows = load_survey_rows(db_path)
    x, y = build_feature_matrix(rows)
    categories = sorted({
        row.get("category_id") for row in rows
        if row.get("category_id") in CATEGORY_ORDER
        and float(row.get("quoted_price_pkr") or 0) > 0
    })
    if len(y) < 35 or set(CATEGORY_ORDER) - set(categories):
        raise ProtocolError(
            "INSUFFICIENT_TRAINING_DATA",
            "At least 35 usable rows and all seven categories are required.",
            status=422,
        )
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.2, random_state=42
    )
    evaluation_model = RandomForestRegressor(
        n_estimators=200, random_state=42, n_jobs=-1
    )
    evaluation_model.fit(x_train, y_train)
    mae = float(mean_absolute_error(y_test, evaluation_model.predict(x_test)))
    model = RandomForestRegressor(n_estimators=200, random_state=42, n_jobs=-1)
    model.fit(x, y)
    destination = Path(model_path or PRICE_MODEL_PATH)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("wb") as handle:
        pickle.dump(model, handle, protocol=pickle.HIGHEST_PROTOCOL)
    return {
        "model_path": str(destination),
        "rows": len(y),
        "mae_pkr": round(mae, 2),
        "categories": categories,
    }


def main() -> None:
    """Initialize/seed the database, add synthetic rows if needed, then train."""
    initialize_schema(DB_PATH)
    seed_database(DB_PATH, SEED_DIR)
    conn = get_connection(DB_PATH)
    try:
        count = conn.execute("SELECT COUNT(*) FROM survey_rates").fetchone()[0]
    finally:
        conn.close()
    if not count:
        from app.pricing.generate_synthetic_survey import generate_rows
        import csv
        with (SEED_DIR / "lahore_areas.csv").open(newline="", encoding="utf-8-sig") as handle:
            area_rows = list(csv.DictReader(handle))
        synthetic = generate_rows(area_rows)
        conn = get_connection(DB_PATH)
        try:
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
                    for row in synthetic
                ],
            )
            conn.commit()
        finally:
            conn.close()
    print(train_price_model())


if __name__ == "__main__":
    main()
