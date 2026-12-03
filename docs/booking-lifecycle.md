# Apna Mistri booking lifecycle

## Booking states

A booking is created as **Pending**. The assigned, approved worker may accept it
(**Accepted**) or decline it (**Declined**). An accepted worker may start the job
(**InProgress**) and complete it (**Completed**). A customer may cancel a
**Pending** or **Accepted** booking (**Cancelled**); in-progress and completed
jobs cannot be cancelled through this workflow.

## Acceptance and availability lock

Acceptance is performed in an immediate SQLite transaction. The service checks
that the booking belongs to the worker, the booking is Pending, the worker is
approved, and no other Accepted/InProgress booking exists. It then marks the
booking Accepted and the worker Busy atomically. Completion releases the worker
to Available. Cancelling an Accepted booking also releases availability when no
other active booking remains.

Workers cannot manually set themselves Available while an Accepted or
InProgress booking exists. Availability changes are persisted and broadcast to
connected clients through the in-process event broadcaster.

## Ratings, complaints and trust

Only the customer who owns a Completed booking can submit one rating (1–5).
The worker's trust score is recomputed from source ratings, upheld complaint
decisions, and completed bookings. Customers may complain about an Accepted,
InProgress or Completed booking. An administrator resolves a complaint as
Upheld or NotUpheld; only Upheld decisions affect the trust score.

## Audit events

The event log records `booking.created`, `booking.accepted`, `booking.declined`,
`booking.started`, `booking.completed`, `booking.cancelled`,
`availability.changed`, `rating.created`, `complaint.created`,
`complaint.resolved`, and `trust.recomputed`. Audit data is stored in
`event_logs.event_data_json` with actor, entity type and entity ID columns.

## Privacy

Customer-facing booking, rating and complaint responses expose only their
documented fields. They never include CNIC, phone numbers, or password hashes.
