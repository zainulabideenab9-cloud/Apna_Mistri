"""Customer-facing worker discovery service."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from app.config import DB_PATH
from app.database.connection import get_connection
from app.matching.area_graph import load_area_graph
from app.matching.kdtree_index import KDTreeIndex
from app.matching.worker_matcher import rank_workers
from app.protocol.errors import ProtocolError


class WorkerSearchService:
    """Search approved, available workers within an area and its neighbors."""

    def __init__(self, db_path: str | Path | None = None):
        self.db_path = db_path or DB_PATH

    def search_workers(self, category_id: str, area_id: str, limit: int = 20) -> list[dict[str, Any]]:
        """Return privacy-safe workers ordered by area tier, distance and trust."""
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 50:
            raise ProtocolError("VALIDATION_ERROR", "limit must be an integer from 1 to 50.")
        graph = load_area_graph(self.db_path)
        search_ids = graph.search_area_ids(area_id)
        conn = get_connection(self.db_path)
        try:
            category = conn.execute(
                "SELECT category_id, category_name FROM job_categories "
                "WHERE category_id = ? AND is_active = 1", (category_id,)
            ).fetchone()
            if category is None:
                raise ProtocolError("INVALID_CATEGORY", "Category does not exist or is inactive.", status=404)
            placeholders = ",".join("?" for _ in search_ids)
            sql = f"""
                SELECT wp.user_id AS worker_user_id, u.name,
                       wp.service_category_id AS category_id, jc.category_name,
                       wp.area_id, a.area_name, wp.trust_score, wp.availability
                FROM worker_profiles wp
                JOIN users u ON u.user_id = wp.user_id
                JOIN job_categories jc ON jc.category_id = wp.service_category_id
                JOIN areas a ON a.area_id = wp.area_id
                WHERE wp.service_category_id = ?
                  AND wp.area_id IN ({placeholders})
                  AND wp.verification_status = 'Approved'
                  AND wp.availability = 'Available'
                  AND COALESCE(u.is_active, 1) = 1
            """
            rows = [dict(r) for r in conn.execute(sql, (category_id, *search_ids)).fetchall()]
            area_coords = {aid: graph.coordinates(aid) for aid in search_ids}
            origin = graph.coordinates(area_id)
            # Index construction validates and indexes worker coordinates. Ranking
            # uses exact haversine distances and tier-first ordering.
            worker_index = KDTreeIndex((r["worker_user_id"], *area_coords[str(r["area_id"])]) for r in rows)
            worker_index.nearest(*origin, k=len(rows))
            for row in rows:
                row["average_rating"] = conn.execute(
                    "SELECT AVG(rating) FROM ratings WHERE worker_user_id = ?",
                    (row["worker_user_id"],)
                ).fetchone()[0]
                row["average_rating"] = round(float(row["average_rating"]), 2) if row["average_rating"] is not None else None
                row["completed_jobs"] = conn.execute(
                    "SELECT COUNT(*) FROM bookings WHERE worker_user_id = ? AND status = 'Completed'",
                    (row["worker_user_id"],)
                ).fetchone()[0]
            ranked = rank_workers(rows, search_ids, origin, area_coords)
            safe_fields = (
                "worker_user_id", "name", "category_id", "category_name", "area_id",
                "area_name", "distance_km", "match_tier", "trust_score",
                "availability", "average_rating", "completed_jobs",
            )
            return [{key: worker.get(key) for key in safe_fields} for worker in ranked[:limit]]
        finally:
            conn.close()
