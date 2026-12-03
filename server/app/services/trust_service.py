"""Worker trust-score persistence and audit-event service."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError
from app.trust.score_calculator import compute_trust_score


class TrustService:
    """Recompute trust from ratings, upheld complaint decisions and completed jobs."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = db_path or DB_PATH

    def recompute(self, worker_user_id: int) -> dict[str, Any]:
        """Recompute idempotently and record a schema-correct audit event."""
        if isinstance(worker_user_id, bool) or not isinstance(worker_user_id, int) or worker_user_id <= 0:
            raise ProtocolError("VALIDATION_ERROR", "worker_user_id must be a positive integer.")
        conn = get_connection(self.db_path)
        try:
            worker = conn.execute(
                "SELECT 1 FROM worker_profiles WHERE user_id=?", (worker_user_id,)
            ).fetchone()
            if worker is None:
                raise ProtocolError("WORKER_NOT_FOUND", "Worker profile was not found.", status=404)
            ratings = [
                int(row["rating"]) for row in conn.execute(
                    "SELECT rating FROM ratings WHERE worker_user_id=?", (worker_user_id,)
                ).fetchall()
            ]
            upheld = int(conn.execute(
                "SELECT COUNT(*) FROM complaints WHERE worker_user_id=? AND decision='Upheld'",
                (worker_user_id,),
            ).fetchone()[0])
            completed = int(conn.execute(
                "SELECT COUNT(*) FROM bookings WHERE worker_user_id=? AND status='Completed'",
                (worker_user_id,),
            ).fetchone()[0])
            score = compute_trust_score(ratings, upheld, completed)
            conn.execute(
                "UPDATE worker_profiles SET trust_score=? WHERE user_id=?",
                (score, worker_user_id),
            )
            conn.execute(
                """INSERT INTO event_logs
                   (actor_user_id, event_type, entity_type, entity_id, event_data_json)
                   VALUES (?, 'trust.recomputed', 'worker', ?, ?)""",
                (
                    worker_user_id,
                    str(worker_user_id),
                    json.dumps({"trust_score": score}, separators=(",", ":")),
                ),
            )
            conn.commit()
            return {
                "worker_user_id": worker_user_id,
                "trust_score": score,
                "ratings_count": len(ratings),
                "upheld_complaints": upheld,
                "completed_jobs": completed,
            }
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_score(self, worker_user_id: int) -> float:
        """Return a worker's stored trust score or a safe not-found error."""
        conn = get_connection(self.db_path)
        try:
            row = conn.execute(
                "SELECT trust_score FROM worker_profiles WHERE user_id=?",
                (worker_user_id,),
            ).fetchone()
            if row is None:
                raise ProtocolError("WORKER_NOT_FOUND", "Worker profile was not found.", status=404)
            return float(row["trust_score"])
        finally:
            conn.close()
