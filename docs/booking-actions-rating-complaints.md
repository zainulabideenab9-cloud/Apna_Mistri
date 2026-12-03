# Apna Mistri — Booking Actions, Ratings and Complaints (Chunk 11)

## Booking lifecycle

```text
Customer creates booking
        |
        v
     Pending ----------------------> Declined
        |
   Worker accepts
        v
     Accepted  (worker becomes Busy)
        |
   Worker starts
        v
    InProgress
        |
   Worker completes
        v
    Completed  (worker becomes Available)
        |
        +---- Customer can submit one rating (1–5)
        |
        +---- Customer can submit a complaint
```

Worker booking actions send a `booking_id` integer:
- `worker.bookings.accept` — Pending to Accepted; backend marks the worker Busy.
- `worker.bookings.decline` — Pending to Declined.
- `worker.bookings.start` — Accepted to InProgress.
- `worker.bookings.complete` — InProgress to Completed; backend frees the worker.

The worker app groups Pending requests under **Nayi Bookings**, Accepted and
InProgress work under **Jari Kaam**, and Completed, Declined and Cancelled
records under booking history. The worker can refresh manually.

## Availability event refresh

`ApiClient.events` emits server envelopes such as:

```json
{
  "type": "event",
  "event": "availability.changed",
  "data": {
    "worker_user_id": 12,
    "availability": "Busy",
    "reason": "booking_accepted"
  }
}
```

The worker booking screen listens for `type == event` and
`event == availability.changed`, then reloads its booking list. Normal
request/response traffic remains handled by `ApiClient`.

## Customer ratings

A customer can rate only a Completed booking, and the backend permits one
rating per booking. The app sends:

```json
{
  "booking_id": 101,
  "rating": 5,
  "review": "Great work"
}
```

`rating` is an integer from 1 through 5. `review` is optional. Backend
validation errors, including duplicate-rating errors, are shown to the
customer using the server's `ApiException.message`.

## Customer complaints

The complaint form sends:

```json
{
  "booking_id": 101,
  "description": "The agreed repair was not completed."
}
```

A non-empty description is required. The customer can also view their own
complaints with their complaint ID, description and current status (for
example, Open or Resolved).

## Customer history and status

The customer history requests `customer.bookings.list`, sorts the results
newest first, and displays a status chip for each booking. Selecting a row
opens its booking status timeline. Pending bookings retain the cancellation
action. Completed bookings expose **Rate Karen** and **Complaint Karen**.

## Privacy and implementation

- Worker booking cards show booking details returned by the backend only.
- Customer rating and complaint requests use the authenticated `ApiClient`,
  which injects the session token inside the request payload.
- The UI does not request or display worker CNIC, phone number or password
  hashes.
- Trust-score changes and worker availability transitions are computed by the
  backend; the Flutter app displays returned data and does not calculate them.
