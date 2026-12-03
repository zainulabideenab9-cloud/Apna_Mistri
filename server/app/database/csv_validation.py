"""Validate Apna Mistri seed CSVs before database seeding.

Assumption: header validation is order-independent but rejects both missing
and additional columns. Survey IDs are optional because the database seeder
generates its own identifiers and ignores the optional Google Sheets column.
"""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from typing import Any

try:
    from app.pricing.data_loader import CATEGORY_ORDER
except (ImportError, AttributeError):
    CATEGORY_ORDER = (
        "electrician", "plumber", "ac_technician", "motor_mechanic",
        "carpenter", "painter", "general_technician",
    )

CATEGORY_HEADER = {"category_id", "category_name", "is_active"}
AREA_HEADER = {
    "area_id", "area_name", "latitude", "longitude",
    "neighbor_area_ids", "is_active",
}
SURVEY_REQUIRED = {
    "category_id", "area_id", "service_description", "quoted_price_pkr",
    "survey_date", "source_type", "notes",
}
SURVEY_ALLOWED = SURVEY_REQUIRED | {"survey_id"}
AREA_SOURCE_HEADER = {
    "area_id", "area_name", "latitude", "longitude", "source_name",
    "source_url", "source_type", "verification_status", "notes",
}


def _read_csv(path: Path, errors: list[str], required_header: set[str],
              label: str, optional_header: set[str] | None = None) -> list[dict[str, str]]:
    if not path.is_file():
        errors.append(f"{label}: required file is missing ({path.name}).")
        return []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            headers = set(reader.fieldnames or [])
            accepted = optional_header or required_header
            if headers != accepted and not (optional_header is not None and headers == required_header):
                errors.append(
                    f"{label}: header must contain exactly {', '.join(sorted(required_header))}"
                    + (" with optional survey_id." if optional_header else ".")
                )
                return []
            if len(reader.fieldnames or []) != len(headers):
                errors.append(f"{label}: duplicate column names are not allowed.")
                return []
            return [
                {key: (value or "").strip() for key, value in row.items() if key is not None}
                for row in reader
            ]
    except (OSError, UnicodeError, csv.Error) as exc:
        errors.append(f"{label}: could not read CSV ({exc}).")
        return []


def _active(value: str, label: str, errors: list[str]) -> None:
    if value not in {"0", "1"}:
        errors.append(f"{label}: is_active must be 0 or 1.")


def validate_seed_directory(seed_dir: str | Path) -> dict[str, Any]:
    """Return a complete validation report without raising for bad input data."""
    directory = Path(seed_dir)
    errors: list[str] = []
    warnings: list[str] = []
    categories = _read_csv(
        directory / "job_categories.csv", errors, CATEGORY_HEADER, "job_categories.csv"
    )
    areas = _read_csv(
        directory / "lahore_areas.csv", errors, AREA_HEADER, "lahore_areas.csv"
    )

    category_ids: list[str] = []
    category_names: set[str] = set()
    for index, row in enumerate(categories, start=2):
        category_id = row.get("category_id", "")
        category_name = row.get("category_name", "")
        if not category_id:
            errors.append(f"job_categories.csv row {index}: category_id is required.")
        category_ids.append(category_id)
        if not category_name:
            errors.append(f"job_categories.csv row {index}: category_name is required.")
        elif category_name.casefold() in category_names:
            errors.append(f"job_categories.csv row {index}: duplicate category_name '{category_name}'.")
        category_names.add(category_name.casefold())
        _active(row.get("is_active", ""), f"job_categories.csv row {index}", errors)

    expected = list(CATEGORY_ORDER)
    if len(category_ids) != len(set(category_ids)):
        errors.append("job_categories.csv: duplicate category_id values.")
    if set(category_ids) != set(expected) or len(category_ids) != len(expected):
        missing = sorted(set(expected) - set(category_ids))
        extra = sorted(set(category_ids) - set(expected))
        errors.append(
            "job_categories.csv: category IDs must be exactly the seven supported IDs"
            f" (missing={missing}, extra={extra})."
        )

    area_ids: list[str] = []
    area_names: set[str] = set()
    neighbor_map: dict[str, list[str]] = {}
    for index, row in enumerate(areas, start=2):
        area_id, area_name = row.get("area_id", ""), row.get("area_name", "")
        if not area_id:
            errors.append(f"lahore_areas.csv row {index}: area_id is required.")
        if area_id in area_ids:
            errors.append(f"lahore_areas.csv row {index}: duplicate area_id '{area_id}'.")
        area_ids.append(area_id)
        if not area_name:
            errors.append(f"lahore_areas.csv row {index}: area_name is required.")
        if area_name.casefold() in area_names:
            errors.append(f"lahore_areas.csv row {index}: duplicate area_name '{area_name}'.")
        area_names.add(area_name.casefold())
        for column, low, high in (("latitude", -90, 90), ("longitude", -180, 180)):
            try:
                number = float(row.get(column, ""))
                if not low <= number <= high:
                    raise ValueError
            except (TypeError, ValueError):
                errors.append(
                    f"lahore_areas.csv row {index}: {column} must be numeric in range {low}..{high}."
                )
        _active(row.get("is_active", ""), f"lahore_areas.csv row {index}", errors)
        raw_neighbors = row.get("neighbor_area_ids", "")
        if raw_neighbors:
            tokens = raw_neighbors.split("|")
            if any(not token.strip() for token in tokens):
                errors.append(f"lahore_areas.csv row {index}: neighbor IDs contain an empty token.")
            cleaned = [token.strip() for token in tokens]
            if len(cleaned) != len(set(cleaned)):
                errors.append(f"lahore_areas.csv row {index}: duplicate neighbor IDs.")
            if area_id in cleaned:
                errors.append(f"lahore_areas.csv row {index}: self-neighbor reference is not allowed.")
            neighbor_map[area_id] = cleaned
        else:
            neighbor_map[area_id] = []

    if len(area_ids) != len(set(area_ids)):
        # The row-specific error above identifies duplicate rows; this also guards map use.
        pass
    known_areas = set(area_ids)
    for area_id, neighbors in neighbor_map.items():
        for neighbor in neighbors:
            if neighbor not in known_areas:
                errors.append(
                    f"lahore_areas.csv: area '{area_id}' references unknown neighbor '{neighbor}'."
                )

    # Optional provenance audit for representative area coordinates.
    source_path = directory / "lahore_areas_sources.csv"
    source_rows: list[dict[str, str]] = []
    if source_path.exists():
        source_rows = _read_csv(
            source_path, errors, AREA_SOURCE_HEADER,
            "lahore_areas_sources.csv"
        )
        area_by_id = {row.get("area_id", ""): row for row in areas}
        source_ids: list[str] = []
        for index, source_row in enumerate(source_rows, start=2):
            source_id = source_row.get("area_id", "")
            source_ids.append(source_id)
            if not source_id:
                errors.append(f"lahore_areas_sources.csv row {index}: area_id is required.")
            if source_id not in area_by_id:
                errors.append(f"lahore_areas_sources.csv row {index}: unknown area_id '{source_id}'.")
            else:
                area_row = area_by_id[source_id]
                for coordinate in ("latitude", "longitude"):
                    try:
                        source_value = float(source_row.get(coordinate, ""))
                        area_value = float(area_row.get(coordinate, ""))
                        if abs(source_value - area_value) > 0.002:
                            errors.append(
                                f"lahore_areas_sources.csv row {index}: {coordinate} does not match "
                                f"lahore_areas.csv for area '{source_id}' within 0.002 degrees."
                            )
                    except (TypeError, ValueError):
                        errors.append(
                            f"lahore_areas_sources.csv row {index}: {coordinate} must be numeric."
                        )
            if not source_row.get("source_url", "").startswith(("http://", "https://")):
                errors.append(f"lahore_areas_sources.csv row {index}: source_url must start with http:// or https://.")
            if not source_row.get("source_name", ""):
                errors.append(f"lahore_areas_sources.csv row {index}: source_name is required.")
            if not source_row.get("source_type", ""):
                errors.append(f"lahore_areas_sources.csv row {index}: source_type is required.")
            if source_row.get("verification_status", "") not in {
                "verified_centroid", "representative_point"
            }:
                errors.append(
                    f"lahore_areas_sources.csv row {index}: invalid verification_status."
                )
        if len(source_ids) != len(set(source_ids)):
            errors.append("lahore_areas_sources.csv: duplicate area_id values.")
        missing_sources = sorted(set(area_ids) - set(source_ids))
        extra_sources = sorted(set(source_ids) - set(area_ids))
        if missing_sources or extra_sources or len(source_ids) != len(area_ids):
            errors.append(
                "lahore_areas_sources.csv: source coverage must exactly match area IDs "
                f"(missing={missing_sources}, extra={extra_sources})."
            )
    else:
        warnings.append(
            "lahore_areas_sources.csv not present; area coordinates are not source-audited"
        )

    survey_rows: list[dict[str, str]] = []
    survey_path = directory / "survey_rates.csv"
    if survey_path.exists():
        survey_rows = _read_csv(
            survey_path, errors, SURVEY_REQUIRED, "survey_rates.csv", SURVEY_ALLOWED
        )
        covered: set[str] = set()
        known_categories = set(expected)
        for index, row in enumerate(survey_rows, start=2):
            category_id = row.get("category_id", "")
            if category_id not in known_categories:
                errors.append(f"survey_rates.csv row {index}: unknown category_id '{category_id}'.")
            else:
                covered.add(category_id)
            area_id = row.get("area_id", "")
            if area_id and area_id not in known_areas:
                errors.append(f"survey_rates.csv row {index}: unknown area_id '{area_id}'.")
            if not row.get("service_description", ""):
                errors.append(f"survey_rates.csv row {index}: service_description is required.")
            try:
                price = float(row.get("quoted_price_pkr", ""))
                if price <= 0:
                    raise ValueError
                if price > 100000:
                    warnings.append(
                        f"survey_rates.csv row {index}: quoted price {price:g} PKR is extreme; review it."
                    )
            except (TypeError, ValueError):
                errors.append(f"survey_rates.csv row {index}: quoted_price_pkr must be numeric and greater than 0.")
            survey_date = row.get("survey_date", "")
            try:
                parsed = date.fromisoformat(survey_date)
                if parsed.isoformat() != survey_date:
                    raise ValueError
            except ValueError:
                errors.append(f"survey_rates.csv row {index}: survey_date must be valid YYYY-MM-DD.")
            if row.get("source_type", "") not in {"survey", "synthetic_dev"}:
                errors.append(f"survey_rates.csv row {index}: source_type must be survey or synthetic_dev.")
        missing_coverage = sorted(known_categories - covered)
        if missing_coverage:
            errors.append(
                f"survey_rates.csv: every supported category must be covered; missing {missing_coverage}."
            )

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "counts": {
            "categories": len(categories),
            "areas": len(areas),
            "survey_rows": len(survey_rows),
            "area_sources": len(source_rows),
        },
    }
