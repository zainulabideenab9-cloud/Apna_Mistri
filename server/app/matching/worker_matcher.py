"""Deterministic worker ranking for same-area and adjacent-area discovery."""
from __future__ import annotations

from typing import Any, Iterable


def rank_workers(
    workers: Iterable[dict[str, Any]],
    search_area_ids: list[str],
    origin: tuple[float, float],
    area_coordinates: dict[str, tuple[float, float]],
) -> list[dict[str, Any]]:
    """Add distance/tier, exclude out-of-scope workers, and sort deterministically."""
    from app.matching.kdtree_index import haversine_km

    allowed = set(search_area_ids)
    ranked: list[dict[str, Any]] = []
    for source in workers:
        worker = dict(source)
        area_id = str(worker.get("area_id", ""))
        if area_id not in allowed or area_id not in area_coordinates:
            continue
        lat, lon = area_coordinates[area_id]
        worker["distance_km"] = round(haversine_km(origin[0], origin[1], lat, lon), 2)
        worker["match_tier"] = 0 if area_id == search_area_ids[0] else 1
        ranked.append(worker)
    ranked.sort(key=lambda w: (
        w["match_tier"], w["distance_km"],
        -float(w.get("trust_score", 50)), str(w.get("worker_user_id", "")),
    ))
    return ranked
