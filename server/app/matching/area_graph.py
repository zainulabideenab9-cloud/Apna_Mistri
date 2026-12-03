"""Active-area adjacency graph.

Assumption: areas are identified by area_id and neighbors are pipe-separated IDs.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable

from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError


def parse_neighbor_ids(raw: str | None) -> list[str]:
    """Parse pipe-separated neighbor IDs, preserving order and removing duplicates."""
    if not raw:
        return []
    return list(dict.fromkeys(part.strip() for part in str(raw).split("|") if part.strip()))


class AreaGraph:
    """In-memory graph containing active areas and their active neighbors."""

    def __init__(self, areas: Iterable[dict[str, Any] | sqlite3.Row]):
        self._areas: dict[str, dict[str, Any]] = {}
        for area in areas:
            item = dict(area)
            area_id = str(item["area_id"])
            active = item.get("is_active", 1)
            if active in (0, False, "0", "false", "False"):
                continue
            self._areas[area_id] = item

    def exists(self, area_id: str) -> bool:
        """Return whether the area exists and is active."""
        return str(area_id) in self._areas

    def _require(self, area_id: str) -> dict[str, Any]:
        item = self._areas.get(str(area_id))
        if item is None:
            raise ProtocolError("INVALID_AREA", "Area does not exist or is inactive.", status=404)
        return item

    def neighbors(self, area_id: str) -> list[str]:
        """Return active, known adjacent area IDs."""
        item = self._require(area_id)
        return [n for n in parse_neighbor_ids(item.get("neighbor_area_ids")) if n in self._areas]

    def search_area_ids(self, area_id: str) -> list[str]:
        """Return the requested area followed by its active adjacent areas."""
        return [str(area_id), *self.neighbors(area_id)]

    def coordinates(self, area_id: str) -> tuple[float, float]:
        """Return latitude and longitude for an active area."""
        item = self._require(area_id)
        try:
            return float(item["latitude"]), float(item["longitude"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ProtocolError("INVALID_AREA", "Area coordinates are unavailable.", status=404) from exc


def load_area_graph(db_path: str | Path | None = None) -> AreaGraph:
    """Load active and inactive area records; AreaGraph filters inactive records."""
    conn = get_connection(db_path or DB_PATH)
    try:
        rows = conn.execute(
            "SELECT area_id, area_name, latitude, longitude, neighbor_area_ids, is_active FROM areas"
        ).fetchall()
        return AreaGraph(rows)
    finally:
        conn.close()
