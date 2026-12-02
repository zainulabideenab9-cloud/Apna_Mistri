"""Seed job categories and Lahore areas from the checked-in CSV files."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

from .. import config
from .connection import get_connection, initialize_schema


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(f"Seed CSV not found: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def seed_database(db_path: str | Path | None = None, seed_dir: str | Path | None = None) -> None:
    directory = Path(seed_dir) if seed_dir is not None else config.SEED_DIR
    categories = _read_csv(directory / "job_categories.csv")
    areas = _read_csv(directory / "lahore_areas.csv")

    initialize_schema(db_path)

    with get_connection(db_path) as connection:
        for row in categories:
            connection.execute(
                """
                INSERT INTO job_categories (category_id, category_name, is_active)
                VALUES (?, ?, ?)
                ON CONFLICT(category_id) DO UPDATE SET
                    category_name = excluded.category_name,
                    is_active = excluded.is_active
                """,
                (row["category_id"].strip(), row["category_name"].strip(), int(row.get("is_active", "1"))),
            )

        # Insert areas first; neighbor references are stored as stable IDs.
        for row in areas:
            connection.execute(
                """
                INSERT INTO areas
                    (area_id, area_name, latitude, longitude, neighbor_area_ids, is_active)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(area_id) DO UPDATE SET
                    area_name = excluded.area_name,
                    latitude = excluded.latitude,
                    longitude = excluded.longitude,
                    neighbor_area_ids = excluded.neighbor_area_ids,
                    is_active = excluded.is_active
                """,
                (
                    row["area_id"].strip(),
                    row["area_name"].strip(),
                    float(row["latitude"]),
                    float(row["longitude"]),
                    row.get("neighbor_area_ids", "").strip(),
                    int(row.get("is_active", "1")),
                ),
            )

        known_ids = {
            row["area_id"] for row in connection.execute("SELECT area_id FROM areas").fetchall()
        }
        for row in areas:
            neighbors = [item.strip() for item in row.get("neighbor_area_ids", "").split("|") if item.strip()]
            missing = sorted(set(neighbors) - known_ids)
            if missing:
                raise ValueError(
                    f"Area {row['area_id']} references unknown neighbor IDs: {', '.join(missing)}"
                )


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed Apna Mistri categories and Lahore areas.")
    parser.add_argument("--db", default=str(config.DB_PATH))
    parser.add_argument("--seed-dir", default=str(config.SEED_DIR))
    args = parser.parse_args()
    seed_database(args.db, args.seed_dir)
    print(f"Seed data imported into: {args.db}")


if __name__ == "__main__":
    main()
