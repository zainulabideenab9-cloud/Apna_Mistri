"""Deterministic worker trust-score formula."""
from __future__ import annotations

import math
from collections.abc import Iterable

from app.protocol.errors import ProtocolError


def compute_trust_score(ratings: Iterable[int], upheld_complaints: int, completed_jobs: int) -> float:
    """Calculate a 0–100 score from ratings, upheld complaints and completed jobs."""
    values = list(ratings)
    if (isinstance(upheld_complaints, bool) or not isinstance(upheld_complaints, int) or upheld_complaints < 0
            or isinstance(completed_jobs, bool) or not isinstance(completed_jobs, int) or completed_jobs < 0):
        raise ProtocolError("VALIDATION_ERROR", "Counts must be non-negative integers.")
    for rating in values:
        if isinstance(rating, bool) or not isinstance(rating, int) or not 1 <= rating <= 5:
            raise ProtocolError("VALIDATION_ERROR", "Ratings must be integers from 1 to 5.")
    score = 50.0
    if values:
        score += (sum(values) / len(values) - 3) * 12
    score += min(completed_jobs, 20) * 0.5
    score -= min(upheld_complaints, 4) * 10
    return round(max(0.0, min(100.0, score)), 2)
