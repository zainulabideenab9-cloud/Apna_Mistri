# Apna Mistri Worker Trust Score

## Formula

| Component | Adjustment |
|---|---:|
| Starting baseline | 50 points |
| Ratings | `(mean rating − 3) × 12`, when at least one rating exists |
| Completed jobs | `+0.5` per job, capped at 20 jobs (+10 maximum) |
| Upheld complaints | `−10` per complaint, capped at 4 complaints (−40 maximum) |
| Final score | Clamp to 0–100 and round to 2 decimal places |

Ratings must be integer values from 1 to 5. Complaint and completed-job
counts must be non-negative integers. With no ratings, the rating adjustment
is zero, so a worker with no activity starts at 50.

## Recalculation and idempotency
The score is derived from source rows in `ratings`, `complaints` and
`bookings`; the stored `worker_profiles.trust_score` is only a cached result.
Recomputation reads those source rows and replaces the stored score rather
than incrementing/decrementing it. Repeating the operation without changing
source rows therefore produces the same score.

Recompute after a rating is added/changed/deleted, a complaint decision changes
to or from `Upheld`, or a booking changes to or from `Completed`. The service
also writes a `trust.recomputed` event-log record containing the resulting
score for auditability.

## Bounds and privacy
The score is always between 0 and 100. Customer-facing worker results must not
expose CNIC, phone numbers, password hashes, or other authentication secrets.
The score is a platform signal, not a guarantee of workmanship or safety; it
should be interpreted alongside verification status, ratings and complaint
handling procedures.
