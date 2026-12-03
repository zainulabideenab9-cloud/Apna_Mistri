"""Seed reference tables and optional synthetic survey data from CSV files.

Assumption: CSV headers for category/area rows match the existing table column
names; survey CSV uses the exact survey_rates columns documented by the schema.
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Any

from .. import config
from .connection import get_connection, initialize_schema


def _read_csv(path: Path) -> list[dict[str, str]]:
    """Read a UTF-8 CSV with BOM support, preserving the established error."""
    if not path.exists():
        raise FileNotFoundError(f"Seed CSV not found: {path}")
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def _clean(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _seed_categories(conn, rows: list[dict[str, str]]) -> None:
    for row in rows:
        category_id = _clean(row.get("category_id"))
        category_name = _clean(row.get("category_name"))
        is_active = int(_clean(row.get("is_active") or "1"))
        conn.execute(
            """
            INSERT INTO job_categories (category_id, category_name, is_active)
            VALUES (?, ?, ?)
            ON CONFLICT(category_id) DO UPDATE SET
                category_name=excluded.category_name,
                is_active=excluded.is_active
            """,
            (category_id, category_name, is_active),
        )


def _seed_areas(conn, rows: list[dict[str, str]]) -> None:
    for row in rows:
        area_id = _clean(row.get("area_id"))
        area_name = _clean(row.get("area_name"))
        latitude = float(_clean(row.get("latitude")))
        longitude = float(_clean(row.get("longitude")))
        neighbors = _clean(row.get("neighbor_area_ids"))
        is_active = int(_clean(row.get("is_active") or "1"))
        conn.execute(
            """
            INSERT INTO areas (
                area_id, area_name, latitude, longitude,
                neighbor_area_ids, is_active
            ) VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(area_id) DO UPDATE SET
                area_name=excluded.area_name,
                latitude=excluded.latitude,
                longitude=excluded.longitude,
                neighbor_area_ids=excluded.neighbor_area_ids,
                is_active=excluded.is_active
            """,
            (area_id, area_name, latitude, longitude, neighbors, is_active),
        )


def _validate_neighbors(conn) -> None:
    """Validate every pipe-separated neighbor reference after all areas exist."""
    known = {
        row["area_id"]
        for row in conn.execute("SELECT area_id FROM areas").fetchall()
    }
    rows = conn.execute(
        "SELECT area_id, neighbor_area_ids FROM areas"
    ).fetchall()
    for row in rows:
        for neighbor_id in (_clean(part) for part in (row["neighbor_area_ids"] or "").split("|")):
            if neighbor_id and neighbor_id not in known:
                raise ValueError(
                    f"Unknown neighbor area_id {neighbor_id!r} referenced by {row['area_id']!r}."
                )


def _seed_survey_rates(conn, rows: list[dict[str, str]]) -> None:
    """Replace synthetic development rows and insert validated CSV observations."""
    conn.execute("DELETE FROM survey_rates WHERE source_type = 'synthetic_dev'")
    category_ids = {
        row["category_id"]
        for row in conn.execute("SELECT category_id FROM job_categories").fetchall()
    }
    area_ids = {
        row["area_id"]
        for row in conn.execute("SELECT area_id FROM areas").fetchall()
    }
    for row in rows:
        category_id = _clean(row.get("category_id"))
        area_id = _clean(row.get("area_id")) or None
        description = _clean(row.get("service_description"))
        survey_date = _clean(row.get("survey_date"))
        source_type = _clean(row.get("source_type")) or "survey"
        notes = _clean(row.get("notes"))
        try:
            quoted_price = float(_clean(row.get("quoted_price_pkr")))
        except (TypeError, ValueError) as exc:
            raise ValueError(f"Invalid quoted_price_pkr in survey row: {row!r}") from exc
        if category_id not in category_ids:
            raise ValueError(f"Unknown survey category_id: {category_id!r}")
        if area_id is not None and area_id not in area_ids:
            raise ValueError(f"Unknown survey area_id: {area_id!r}")
        if not description or not survey_date:
            raise ValueError("Survey service_description and survey_date are required.")
        if quoted_price <= 0:
            raise ValueError("Survey quoted_price_pkr must be greater than zero.")
        conn.execute(
            """
            INSERT INTO survey_rates (
                category_id, area_id, service_description, quoted_price_pkr,
                survey_date, source_type, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                category_id, area_id, description, quoted_price,
                survey_date, source_type, notes,
            ),
        )


def seed_database(db_path: str | Path | None = None,
                  seed_dir: str | Path | None = None) -> None:
    """Initialize schema, upsert reference CSVs, validate links and seed surveys."""
    database_path = Path(db_path or config.DB_PATH)
    directory = Path(seed_dir or config.SEED_DIR)
    category_rows = _read_csv(directory / "job_categories.csv")
    area_rows = _read_csv(directory / "lahore_areas.csv")
    survey_path = directory / "survey_rates.csv"
    survey_rows = _read_csv(survey_path) if survey_path.exists() else None

    initialize_schema(database_path)
    conn = get_connection(database_path)
    try:
        _seed_categories(conn, category_rows)
        _seed_areas(conn, area_rows)
        _validate_neighbors(conn)
        if survey_rows is not None:
            _seed_survey_rates(conn, survey_rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def main() -> None:
    """Command-line entry point for database initialization and CSV seeding."""
    parser = argparse.ArgumentParser(description="Seed the Apna Mistri database.")
    parser.add_argument("--db", type=Path, default=config.DB_PATH)
    parser.add_argument("--seed-dir", type=Path, default=config.SEED_DIR)
    args = parser.parse_args()
    seed_database(args.db, args.seed_dir)
    print(f"Database seeded successfully: {args.db}")


if __name__ == "__main__":
    main()
