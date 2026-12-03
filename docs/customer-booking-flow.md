# Apna Mistri customer search and booking flow (Chunk 10)

## Customer journey

1. On the customer home screen, the customer taps one of the seven service
   categories.
2. If no area is selected, the app opens the area picker first. The customer
   selects an area, then returns to the requested category.
3. The app requests nearby workers and a fair-price estimate in parallel.
4. The customer reviews worker cards showing name, area, distance, trust score,
   rating (or **No ratings yet**) and completed jobs.
5. The customer opens a worker profile, optionally describes the job, reviews
   the booking summary and confirms.
6. The app creates a `Pending` booking and opens its status timeline.

From a category tap, the core flow is: select area if needed, select worker,
tap **Book Karen**, then **Confirm Booking**. The flow is designed to stay
within five taps before the booking is confirmed.

## Backend requests

Worker search uses `customer.workers.search`:

```json
{
  "category_id": "electrician",
  "area_id": "gulberg",
  "limit": 20
}
```

The response data contains a `workers` array. The backend returns only
approved and available workers. Customer UI models intentionally contain no
CNIC, phone number or password hash.

Price estimate uses `customer.pricing.estimate`:

```json
{
  "category_id": "electrician",
  "area_id": "gulberg"
}
```

The response includes `estimated_min_pkr`, `estimated_max_pkr`, `currency:
PKR` and `is_estimate: true`. The displayed amount is an estimate only, not a
fixed quote or guaranteed final charge. Real survey-backed market data is
still pending; synthetic development data must not be presented as real
market survey evidence. If the backend returns `MODEL_NOT_AVAILABLE`, the app
shows **Price estimate abhi available nahi** and still permits booking.

Booking creation uses `customer.bookings.create`:

```json
{
  "worker_user_id": 7,
  "category_id": "electrician",
  "area_id": "gulberg",
  "job_description": "Ceiling fan repair"
}
```

The description is optional and limited to 1000 characters. The backend
response includes a `booking_id` and initial status, normally `Pending`.

## Booking status meanings

| Status | Meaning |
|---|---|
| `Pending` | Booking request has been sent and awaits the worker. |
| `Accepted` | Worker accepted the request. |
| `InProgress` | Worker has started the job. |
| `Completed` | Worker marked the job complete. |
| `Cancelled` | Customer cancelled while cancellation was allowed. |
| `Declined` | Worker declined the request. |

The status screen shows the booking timeline, provides refresh, and allows
cancellation while the booking is `Pending`.

## Implementation notes

- `BookingController` owns search, estimate, create, refresh and cancellation
  requests and surfaces backend `ApiException.message` values.
- `MODEL_NOT_AVAILABLE` is a soft failure for pricing only; worker search and
  booking remain usable.
- `WorkerResult`, `PriceEstimate` and `CustomerBooking` parse response values
  defensively because some optional display fields may not be returned.
- The customer home screen reuses the existing `AuthController` selected area
  and the Chunk 8 `ServiceArea` and `ServiceCategory` models.
- All requests continue to use the existing `ApiClient` NDJSON contract and
  authenticated token injection.
