"""Trust-score application service and audit event writer."""
from __future__ import annotations

import json
from pathlib import Path
from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError
from app.trust.recompute import gather_trust_inputs, recompute_worker_trust


class TrustService:
    """Read and recompute persisted worker trust scores."""

    def __init__(self, db_path: str | Path | None = None):
        self.db_path = db_path or DB_PATH

    def recompute(self, worker_user_id: str) -> dict:
        """Recompute score and append a trust.recomputed audit event."""
        inputs = gather_trust_inputs(self.db_path, worker_user_id)
        score = recompute_worker_trust(self.db_path, worker_user_id)
        payload = json.dumps({"trust_score": score}, separators=(",", ":"))
        conn = get_connection(self.db_path)
        try:
            conn.execute(
                "INSERT INTO event_logs (event_type, payload) VALUES (?, ?)",
                ("trust.recomputed", payload),
            )
            conn.commit()
        finally:
            conn.close()
        return {
            "worker_user_id": worker_user_id, "trust_score": score,
            "ratings_count": len(inputs["ratings"]),
            "upheld_complaints": inputs["upheld_complaints"],
            "completed_jobs": inputs["completed_jobs"],
        }

    def get_score(self, worker_user_id: str) -> float:
        """Return stored score or WORKER_NOT_FOUND."""
        conn = get_connection(self.db_path)
        try:
            row = conn.execute("SELECT trust_score FROM worker_profiles WHERE user_id=?", (worker_user_id,)).fetchone()
            if row is None:
                raise ProtocolError("WORKER_NOT_FOUND", "Worker profile was not found.", status=404)
            return float(row["trust_score"])
        finally:
            conn.close()
