"""Database aggregation and idempotent worker trust-score recomputation."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from app.config import DB_PATH
from app.database.connection import get_connection
from app.protocol.errors import ProtocolError
from app.trust.score_calculator import compute_trust_score


def gather_trust_inputs(db_path: str | Path, worker_user_id: str) -> dict[str, Any]:
    """Read source-of-truth ratings, upheld complaints and completed bookings."""
    conn = get_connection(db_path)
    try:
        ratings = [int(r[0]) for r in conn.execute(
            "SELECT rating FROM ratings WHERE worker_user_id=?", (worker_user_id,)
        ).fetchall()]
        complaints = conn.execute(
            "SELECT COUNT(*) FROM complaints WHERE worker_user_id=? AND status='Upheld'",
            (worker_user_id,)
        ).fetchone()[0]
        jobs = conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE worker_user_id=? AND status='Completed'",
            (worker_user_id,)
        ).fetchone()[0]
        return {"ratings": ratings, "upheld_complaints": int(complaints), "completed_jobs": int(jobs)}
    finally:
        conn.close()


def recompute_worker_trust(db_path: str | Path, worker_user_id: str) -> float:
    """Recompute from source rows and persist; repeated calls yield the same score."""
    conn = get_connection(db_path)
    try:
        exists = conn.execute("SELECT 1 FROM worker_profiles WHERE user_id=?", (worker_user_id,)).fetchone()
        if exists is None:
            raise ProtocolError("WORKER_NOT_FOUND", "Worker profile was not found.", status=404)
    finally:
        conn.close()
    inputs = gather_trust_inputs(db_path, worker_user_id)
    score = compute_trust_score(**inputs)
    conn = get_connection(db_path)
    try:
        conn.execute("UPDATE worker_profiles SET trust_score=? WHERE user_id=?", (score, worker_user_id))
        conn.commit()
    finally:
        conn.close()
    return score
