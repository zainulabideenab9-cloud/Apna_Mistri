# Apna Mistri administration backend

## Worker verification

Administrators can list workers by Pending, Approved or Rejected status, approve
a worker, or reject a worker with a required reason. Rejection is blocked while
the worker has an Accepted or InProgress booking. Admin-facing worker records
mask CNIC values to their final four digits and never expose phone numbers or
password hashes.

## Dashboard and reference data

The dashboard reports row counts grouped by user role, worker verification and
availability, booking status and complaint status, plus active subscriptions,
ratings and survey-rate totals, and event-log totals. Area management supports
upsert and activation changes. Neighbor IDs are comma-separated at the API
boundary, must refer to existing areas, and cannot refer to the area itself.
Category management only updates one of the existing seven SRS categories;
new pricing categories cannot be created through this API.

## Price-model retraining

An administrator may trigger model retraining through `admin.model.retrain`.
Successful training records `model.retrained` with row count, MAE and category
coverage. A `ProtocolError` failure records `model.retrain_failed` with its
error code and is then returned to the caller.

## Subscriptions

Subscriptions are administrator-managed worker records with a plan name,
status and optional ISO start/expiry values. Workers can view only their own
subscription history and their latest unexpired Active subscription.

## Event-log privacy

Event data is stored in `event_logs.event_data_json`. Logging recursively
removes password, password_hash, CNIC, token and phone keys (case-insensitive).
Only active administrators can list events; results are newest first and can
be filtered by event type.

## Weekly summary boundaries

Weekly reports use UTC weeks beginning Monday by default, or a caller-supplied
ISO date. All reporting windows are half-open: `created_at >= week_start` and
`created_at < week_end_exclusive`. Completion and cancellation counts use
`bookings.updated_at`; complaint-resolution counts use `complaints.resolved_at`.
The exclusive end date is not included.
