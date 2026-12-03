# Apna Mistri SRS Acceptance Testing (Chunk 13)

Run the acceptance suite from the `server/` directory after installing the
backend requirements and ensuring the repository contains the seed CSVs and
Flutter worker screens:

```bash
python -m pytest -q tests/test_acceptance_criteria.py
```

Every backend test creates an isolated temporary SQLite database, calls
`initialize_schema(db_path)` and `seed_database(db_path, seed_dir)`, then uses
the real `Dispatcher` with an `AuthService` configured for that database.
Requests use the production dispatcher envelope:
`{"request_id": "...", "action": "...", "payload": {"token": "..."}}`.

## Acceptance criteria

| ID | Test name | What it proves | Notes |
|---|---|---|---|
| AC-01 | `test_ac01_booking_created_in_four_api_steps` | A customer can register, sign in, search for an eligible worker and create a booking; the booking starts as `Pending`. | Counts the four API calls after the worker has been provisioned and approved for the scenario. |
| AC-02 | `test_ac02_search_filters_workers_and_finishes_quickly` | Search returns approved, available workers, excludes a pending worker and a busy worker, and completes in under three seconds. | The timing threshold is measured on the local test machine and is a smoke/performance guard, not a production SLA. |
| AC-03 | `test_ac03_pricing_estimate_has_structured_model_or_range_response` | All seven SRS categories return either a valid structured PKR estimate or a structured `MODEL_NOT_AVAILABLE` error. | Real market survey data/model training may still be pending. A missing trained model is an expected graceful response, not a crash. |
| AC-04 | `test_ac04_accepting_booking_marks_worker_busy` | Accepting a pending booking changes the worker to Busy and removes the worker from Available search results. | Verifies the customer-facing availability effect after the worker action. |
| AC-05 | `test_ac05_second_booking_for_busy_worker_is_refused` | A worker with an accepted booking cannot be assigned another booking. | Allows the backend's documented busy/conflict error codes. |
| AC-06 | `test_ac06_five_star_rating_increases_worker_trust_score` | Completing a job and receiving a five-star rating causes trust recomputation and increases the score. | Compares the worker's score before and after the rated completion. |
| AC-07 | `test_ac07_admin_approves_worker_resolves_complaint_and_reads_dashboard` | An administrator can approve a pending worker, resolve a complaint, and retrieve dashboard counts. | Administrator credentials are provisioned directly in the temporary database, matching the backend's restricted admin-registration model. |
| AC-08 | `test_ac08_roman_urdu_worker_ui_copy_is_present` | Flutter worker screens contain the Roman Urdu strings `Tasdeeq` and `Meri Bookings`. | Requires the Android worker feature files to be present in the repository at `android_app/lib/features/worker/`. |
| AC-09 | `test_ac09_password_hashes_are_salted_and_not_plaintext` | Stored password hashes are not plaintext and two accounts using the same password receive different salted hashes. | Uses the backend's `hash_password` implementation and reads only the test database. |
| AC-10 | `test_ac10_customer_worker_search_never_exposes_private_fields` | Customer worker-search records do not contain `cnic`, `phone` or `password_hash`. | Checks every returned worker dictionary. |

## Interpreting results

A passing suite is evidence that the listed acceptance paths work against the
current local backend implementation and its real schema. It is not a
substitute for device-level Flutter testing, a deployed-network test, security
review, or validation with genuine market survey observations.

For AC-03, synthetic development observations must not be described as real
market quotes. The estimate endpoint is expected to communicate model
unavailability cleanly until eligible training data and a trained model are
available. For AC-02, repeat timing measurements on the target deployment
hardware before setting any service-level performance commitment.
