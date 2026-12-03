"""CSV seed validation and idempotent survey seeding integration tests."""
from __future__ import annotations

import csv
from pathlib import Path

import pytest

from app.database.connection import get_connection, initialize_schema
from app.database.csv_validation import validate_seed_directory
from app.database.seed_db import seed_database


CATEGORY_IDS = (
    "electrician", "plumber", "ac_technician", "motor_mechanic",
    "carpenter", "painter", "general_technician",
)
CATEGORY_HEADER = ["category_id", "category_name", "is_active"]
AREA_HEADER = [
    "area_id", "area_name", "latitude", "longitude", "neighbor_area_ids", "is_active"
]
SURVEY_HEADER = [
    "survey_id", "category_id", "area_id", "service_description",
    "quoted_price_pkr", "survey_date", "source_type", "notes",
]


def _write_csv(path: Path, header: list[str], rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=header)
        writer.writeheader()
        writer.writerows(rows)


def _categories() -> list[dict[str, object]]:
    return [
        {"category_id": category, "category_name": category.replace("_", " ").title(), "is_active": 1}
        for category in CATEGORY_IDS
    ]


def _areas() -> list[dict[str, object]]:
    return [
        {
            "area_id": "gulberg", "area_name": "Gulberg", "latitude": 31.5204,
            "longitude": 74.3587,
            "neighbor_area_ids": "model_town|garden_town|johar_town|cantt",
            "is_active": 1,
        },
        {
            "area_id": "model_town", "area_name": "Model Town", "latitude": 31.4826,
            "longitude": 74.3260,
            "neighbor_area_ids": "gulberg|garden_town|township|faisal_town",
            "is_active": 1,
        },
        {
            "area_id": "garden_town", "area_name": "Garden Town", "latitude": 31.5030,
            "longitude": 74.3300,
            "neighbor_area_ids": "gulberg|model_town|faisal_town|johar_town",
            "is_active": 1,
        },
        {"area_id": "johar_town", "area_name": "Johar Town", "latitude": 31.4700,
         "longitude": 74.2700, "neighbor_area_ids": "gulberg|garden_town", "is_active": 1},
        {"area_id": "cantt", "area_name": "Cantt", "latitude": 31.5500,
         "longitude": 74.4000, "neighbor_area_ids": "gulberg", "is_active": 1},
        {"area_id": "township", "area_name": "Township", "latitude": 31.4500,
         "longitude": 74.3000, "neighbor_area_ids": "model_town", "is_active": 1},
        {"area_id": "faisal_town", "area_name": "Faisal Town", "latitude": 31.4900,
         "longitude": 74.3100, "neighbor_area_ids": "model_town|garden_town", "is_active": 1},
    ]


def _survey_rows(price: int = 1500, source: str = "synthetic_dev") -> list[dict[str, object]]:
    return [
        {
            "survey_id": "", "category_id": category, "area_id": "gulberg",
            "service_description": "Synthetic development observation",
            "quoted_price_pkr": price + index * 50, "survey_date": "2026-12-03",
            "source_type": source,
            "notes": "Synthetic development data — not a real market survey",
        }
        for index, category in enumerate(CATEGORY_IDS)
    ]


def _build_seed_dir(directory: Path, *, survey: bool = False) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    _write_csv(directory / "job_categories.csv", CATEGORY_HEADER, _categories())
    _write_csv(directory / "lahore_areas.csv", AREA_HEADER, _areas())
    if survey:
        _write_csv(directory / "survey_rates.csv", SURVEY_HEADER, _survey_rows())
    return directory


def test_valid_seed_directory_passes(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed", survey=True)
    report = validate_seed_directory(seed)
    assert report["ok"], report["errors"]
    assert report["counts"] == {"categories": 7, "areas": 7, "survey_rows": 7, "area_sources": 0}


def test_missing_category_file_fails(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed")
    (seed / "job_categories.csv").unlink()
    report = validate_seed_directory(seed)
    assert not report["ok"]
    assert any("job_categories.csv" in error for error in report["errors"])


def test_duplicate_area_fails(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed")
    rows = _areas()
    rows.append(dict(rows[0]))
    _write_csv(seed / "lahore_areas.csv", AREA_HEADER, rows)
    report = validate_seed_directory(seed)
    assert not report["ok"]
    assert any("duplicate area_id" in error for error in report["errors"])


def test_unknown_neighbor_fails(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed")
    rows = _areas()
    rows[0]["neighbor_area_ids"] = "missing_area"
    _write_csv(seed / "lahore_areas.csv", AREA_HEADER, rows)
    report = validate_seed_directory(seed)
    assert not report["ok"]
    assert any("unknown neighbor" in error for error in report["errors"])


def test_invalid_survey_price_date_and_category_fail(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed", survey=True)
    rows = _survey_rows()
    rows[0]["quoted_price_pkr"] = -5
    rows[1]["survey_date"] = "03-12-2026"
    rows[2]["category_id"] = "unknown_category"
    _write_csv(seed / "survey_rates.csv", SURVEY_HEADER, rows)
    report = validate_seed_directory(seed)
    assert not report["ok"]
    assert any("quoted_price_pkr" in error for error in report["errors"])
    assert any("survey_date" in error for error in report["errors"])
    assert any("unknown category_id" in error for error in report["errors"])


def test_survey_coverage_missing_category_fails(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed", survey=True)
    _write_csv(seed / "survey_rates.csv", SURVEY_HEADER, _survey_rows()[:-1])
    report = validate_seed_directory(seed)
    assert not report["ok"]
    assert any("every supported category" in error for error in report["errors"])


def test_extreme_price_is_warning_not_failure(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed", survey=True)
    rows = _survey_rows()
    rows[0]["quoted_price_pkr"] = 250000
    _write_csv(seed / "survey_rates.csv", SURVEY_HEADER, rows)
    report = validate_seed_directory(seed)
    assert report["ok"], report["errors"]
    assert any("extreme" in warning for warning in report["warnings"])


def test_seed_database_inserts_and_replaces_synthetic_rows(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed")
    db_path = tmp_path / "seed.sqlite3"
    initialize_schema(db_path)
    seed_database(db_path, seed)

    survey_file = seed / "survey_rates.csv"
    _write_csv(survey_file, SURVEY_HEADER, _survey_rows(price=1600))
    seed_database(db_path, seed)
    conn = get_connection(db_path)
    try:
        first_count = conn.execute(
            "SELECT COUNT(*) FROM survey_rates WHERE source_type='synthetic_dev'"
        ).fetchone()[0]
        first_min = conn.execute(
            "SELECT MIN(quoted_price_pkr) FROM survey_rates WHERE source_type='synthetic_dev'"
        ).fetchone()[0]
    finally:
        conn.close()
    assert first_count == 7
    assert first_min == 1600

    _write_csv(survey_file, SURVEY_HEADER, _survey_rows(price=2100))
    seed_database(db_path, seed)
    conn = get_connection(db_path)
    try:
        rows = conn.execute(
            """SELECT COUNT(*) AS count, MIN(quoted_price_pkr) AS minimum
               FROM survey_rates WHERE source_type='synthetic_dev'"""
        ).fetchone()
    finally:
        conn.close()
    assert rows["count"] == 7
    assert rows["minimum"] == 2100


SOURCE_HEADER = [
    "area_id", "area_name", "latitude", "longitude", "source_name",
    "source_url", "source_type", "verification_status", "notes",
]


def _source_rows(area_rows):
    return [
        {
            "area_id": row["area_id"],
            "area_name": row["area_name"],
            "latitude": row["latitude"],
            "longitude": row["longitude"],
            "source_name": "Mapcarta (OpenStreetMap/GeoNames/Wikidata)",
            "source_url": f"https://mapcarta.com/{index + 1000}",
            "source_type": "authoritative_geodata",
            "verification_status": "verified_centroid",
            "notes": "Representative area centroid checked 2026-12-03",
        }
        for index, row in enumerate(area_rows)
    ]


def _write_sources(seed: Path, rows):
    _write_csv(seed / "lahore_areas_sources.csv", SOURCE_HEADER, rows)


def test_valid_area_source_audit_passes_and_counts_sources(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed")
    _write_sources(seed, _source_rows(_areas()))
    report = validate_seed_directory(seed)
    assert report["ok"], report["errors"]
    assert report["counts"]["area_sources"] == len(_areas())


def test_missing_area_source_audit_warns_but_does_not_fail(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed")
    report = validate_seed_directory(seed)
    assert report["ok"], report["errors"]
    assert report["counts"]["area_sources"] == 0
    assert any(
        warning == "lahore_areas_sources.csv not present; area coordinates are not source-audited"
        for warning in report["warnings"]
    )


def test_source_coordinate_mismatch_fails(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed")
    rows = _source_rows(_areas())
    rows[0]["latitude"] = 31.9
    _write_sources(seed, rows)
    report = validate_seed_directory(seed)
    assert not report["ok"]
    assert any("does not match" in error for error in report["errors"])


def test_source_coverage_missing_area_fails(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed")
    _write_sources(seed, _source_rows(_areas())[:-1])
    report = validate_seed_directory(seed)
    assert not report["ok"]
    assert any("source coverage must exactly match" in error for error in report["errors"])


def test_invalid_source_verification_status_fails(tmp_path):
    seed = _build_seed_dir(tmp_path / "seed")
    rows = _source_rows(_areas())
    rows[0]["verification_status"] = "official_boundary"
    _write_sources(seed, rows)
    report = validate_seed_directory(seed)
    assert not report["ok"]
    assert any("invalid verification_status" in error for error in report["errors"])


def test_real_seed_directory_validates_when_available():
    real_seed = Path(__file__).resolve().parents[1] / "data" / "seed"
    required = ("job_categories.csv", "lahore_areas.csv")
    if not all((real_seed / name).is_file() for name in required):
        pytest.skip("Repository seed CSV files are not present in this checkout.")
    report = validate_seed_directory(real_seed)
    assert report["ok"], report["errors"]
