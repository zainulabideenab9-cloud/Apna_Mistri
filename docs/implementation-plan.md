# Apna Mistri — 24-Step Implementation Plan

## Purpose and scope

This plan describes how a student team will build **Apna Mistri**, an Android-first, location-based home-services marketplace for Lahore. It connects customers with verified workers across seven categories: electrician, plumber, AC technician, motor mechanic, carpenter, painter and general technician.

The deliverables are:
- A Flutter/Dart Android customer app.
- A Flutter/Dart Android worker app, sharing the same codebase and core components.
- A separate administrator web dashboard.
- A central Python threaded TCP socket server using newline-delimited JSON (NDJSON).
- An SQLite database with the ten SRS core tables.
- KD-tree and Lahore area-adjacency worker matching.
- A RandomForestRegressor pricing model saved as `price_model.pkl`.
- A documented 0–100 trust score, event logs and weekly summary.

**Google Stitch is the primary design tool** for generating customer and worker Android screens. Figma is optional and should only be used to refine or clean up Stitch output when necessary. Google Sheets is used to prepare survey-rate and Lahore area seed datasets.

## Architecture decisions

1. Keep the customer and worker Android apps in one shared Flutter/Dart repository. Use separate entry points or build flavors to produce distinct Android app experiences/APKs.
2. Keep the administrator dashboard as a web application.
3. Keep all business logic in the Python threaded TCP socket backend.
4. Use one UTF-8 JSON object per line over TCP. TCP clients must buffer bytes until newline boundaries; a `recv()` call is not a message boundary.
5. Use SQLite transactions and database constraints for booking integrity. The server is authoritative for verification, availability and booking state.
6. Use Google Stitch first for mobile UI design. Figma is optional, not a required project dependency.
7. Use Google Sheets for data collection/cleanup, then export reviewed CSV files for the Python backend.
8. Do not include real personal data in source control, demo fixtures, prompts or documentation.

---

## Step 1 — Finalize requirements and acceptance criteria

**Goal**

Turn the SRS summary into testable requirements and settle ambiguous business rules before implementation.

**Files to create**
- `docs/requirements.md`
- `docs/acceptance-matrix.md`
- `docs/assumptions-and-decisions.md`

**SRS requirements covered**
- Customer, worker and administrator roles.
- Seven job categories.
- Worker verification and privacy.
- Lahore location matching.
- Pricing, trust score, booking lifecycle, ratings, complaints and subscriptions.
- Event logs and weekly summary.
- All performance and usability acceptance criteria.

**Tests to run**
- Requirements walkthrough with supervisor and team.
- Trace each requirement to an implementation step and test case.
- Review edge cases: simultaneous booking attempts, worker decline, cancellation, upheld complaint, rejected worker and lost connection.
- Agree active booking statuses and when a worker becomes Busy/Available.

**Exit condition**

The team has agreed on booking states, adjacent-area fallback, trust-score formula, price-range calculation and the acceptance-test environment.

---

## Step 2 — Create repository and architecture baseline

**Goal**

Create the monorepo and define the boundaries between Android apps, admin web dashboard, TCP backend, database and ML components.

**Files to create**
- `README.md`
- `.gitignore`
- `docs/architecture.md`
- `docs/team-workflow.md`
- Top-level folders: `android_app/`, `admin_dashboard/`, `server/`, `docs/`, `tools/`

**SRS requirements covered**
- Shared Flutter/Dart codebase for customer and worker Android apps.
- Separate administrator web dashboard.
- Python threaded TCP server, NDJSON and SQLite.
- Practical student-team collaboration.

**Tests to run**
- Clone the repository on another team member's machine.
- Confirm no secrets, local databases, virtual environments or personal data are committed.
- Verify the initial setup instructions on a clean machine.

**Exit condition**

The repository layout and team workflow are approved and reproducible.

---

## Step 3 — Generate Android UI designs in Google Stitch (PRIMARY DESIGN STEP)

**Goal**

Use Google Stitch as the first and primary tool to generate the connected customer and worker Android screen designs. Create two separate Stitch design tasks/projects: one for the customer booking journey and one for the worker Roman Urdu journey.

**Files to create**
- `docs/stitch/design-link.md`
- `docs/stitch/customer-prompt.md`
- `docs/stitch/worker-prompt.md`
- `docs/ui-flow.md`
- `docs/ui-review-checklist.md`

**SRS requirements covered**
- Android customer and worker screens and flows.
- Role-specific navigation.
- Booking request in five steps or fewer.
- Worker registration and pending verification.
- Available/Busy and booking screens.
- Roman Urdu worker UI.
- Error, loading, empty and offline states.

**Google Stitch workflow**
1. Open Google Stitch and create a new mobile app design for Apna Mistri customer experience.
2. Paste the exact customer prompt below as one prompt.
3. Generate the connected customer Android screens and review the flow.
4. Create a separate Stitch design task for the worker app.
5. Paste the exact worker prompt below as one prompt.
6. Generate the worker Android screens and review Roman Urdu copy and state transitions.
7. Iterate in Stitch where screens are missing or inconsistent.
8. Record the Stitch project/share links in `docs/stitch/design-link.md`.
9. Review designs against the acceptance requirements and Android screen sizes.
10. Export or hand off the approved design references for Flutter implementation.

### Exact Google Stitch prompt 1 — Customer booking flow

Copy and paste the following prompt into Google Stitch:

> Design a complete, polished ANDROID MOBILE APP UI for **Apna Mistri**, a Lahore-based home-services marketplace that connects customers with verified local service workers. This is the CUSTOMER app, not the worker app and not an admin website.
>
> **PLATFORM AND VISUAL DIRECTION**
> - Design for Android phones, primarily 360 x 800 dp, with responsive layouts for common Android screen sizes.
> - Use a clean, modern, trustworthy Pakistani marketplace visual style.
> - Use a warm off-white background, deep navy/charcoal text, and a confident teal/green primary action color. Use one restrained accent color for highlights.
> - Use Material Design 3-inspired components, clear typography, accessible contrast, comfortable touch targets, consistent spacing, rounded cards and simple icons.
> - The UI must feel practical and buildable in Flutter, not like a marketing landing page.
> - Use realistic but fictional Lahore area names and fictional worker profiles. Do not include real phone numbers, CNICs, personal data, or real people's photos.
> - Use PKR for price examples.
> - Keep the entire design in English for the customer app, with simple, clear wording.
>
> **PRODUCT SCOPE**
> Customers can find and book verified workers in these seven categories: Electrician, Plumber, AC Technician, Motor Mechanic, Carpenter, Painter and General Technician.
>
> **CREATE A CONNECTED MULTI-SCREEN CUSTOMER BOOKING FLOW WITH THESE SCREENS**
>
> 1. Splash/onboarding: Apna Mistri identity, short value proposition “find trusted local help”, continue and sign-in actions.
> 2. Customer sign-up: name, phone number, password and confirm password; inline validation and show/hide password; explain phone uniqueness; do not ask customers for CNIC.
> 3. Customer sign-in: phone and password. Only show password recovery as a future-feature placeholder if it is not implemented.
> 4. Customer home: greeting, selected Lahore area, profile shortcut, search field, seven service-category cards and a compact trust explanation.
> 5. Lahore area selection: searchable/selectable area list, area name and optional map illustration; manual selection must remain available if location permission is denied. Do not require continuous background location tracking.
> 6. Worker search results: category and area visible; fictional worker cards show name, service, area, distance, trust score, rating, availability and verified status. Present nearby workers first and trust as a secondary signal. Never show pending/rejected workers, CNIC or private verification details. Busy workers cannot have an enabled booking action.
> 7. Worker profile: fictional identity/avatar illustration, verified badge, category, area, distance, trust score, rating, completed-job count and availability. Provide “View estimated price” or “Continue”. Do not display CNIC, private phone details or verification documents.
> 8. Fair price estimate: estimated low-to-high PKR range, selected category and area, and a note that this is an estimate based on service/local survey data, not a guaranteed quote.
> 9. Booking details and confirmation: service, selected worker, area, brief job description and relevant visit/contact details; show price range; allow review before submission. Keep the flow to five steps or fewer from worker selection to booking request submission.
> 10. Booking request status: pending, accepted or declined states; clear status timeline and next action; if declined, provide a route back to verified workers.
> 11. Active booking/details: worker, service, current status and job details; show completion when the worker marks the job complete.
> 12. Rating and review: 1–5 stars and optional short review; rating is available only after completion.
> 13. Complaint submission/status: select relevant booking, describe issue, submit and show open/under review/resolved status. Do not promise a resolution time.
> 14. Booking history and customer profile: active/past bookings, profile and sign-out.
>
> **IMPORTANT UI STATES**
> Include loading, empty, offline, validation-error, server-error, no-worker-found, worker-busy, booking-declined and booking-success states.
>
> **NAVIGATION AND INTERACTION**
> - Show coherent Android navigation, with bottom navigation where appropriate.
> - Make the primary path obvious: Home → Category → Area/Workers → Worker Profile → Price Estimate → Booking Confirmation → Booking Status.
> - Booking request submission must take five steps or fewer after worker selection.
> - Use consistent back navigation and confirmation dialogs.
> - Make buttons, tabs and cards distinct and suitable for Flutter implementation.
>
> **OUTPUT**
> Generate a coherent connected set of Android app screens, not one collage and not a desktop dashboard. Keep reusable components consistent. Prioritize usability, implementation feasibility and SRS requirements over decorative effects.

### Exact Google Stitch prompt 2 — Worker Roman Urdu home and booking screens

Copy and paste the following prompt into Google Stitch as a separate worker-app design task:

> Design a complete, polished **ANDROID MOBILE APP UI for the WORKER side of Apna Mistri**, a Lahore-based home-services marketplace. This is the worker app, not the customer app and not an admin website.
>
> **PLATFORM AND VISUAL DIRECTION**
> - Android phone UI, primarily 360 x 800 dp, responsive to common Android screen sizes.
> - Practical, simple, readable and trustworthy design suitable for workers who may prefer straightforward language and low-complexity navigation.
> - Use a clean light background, dark high-contrast text and teal/green primary actions. Use clear status colors consistently.
> - Use Material Design 3-inspired components, large touch targets, readable typography, simple icons and consistent spacing.
> - Keep screens realistic and straightforward to implement in Flutter.
> - Use fictional worker details only. Do not include real names, phone numbers, CNICs or personal data.
> - The entire worker-facing interface must use **Roman Urdu**, not Urdu script and not English-only labels. Keep technical terms familiar where needed.
>
> **PRODUCT SCOPE**
> Workers provide one or more of these services: Electrician, Plumber, AC Technician, Motor Mechanic, Carpenter, Painter and General Technician.
>
> **CREATE A CONNECTED MULTI-SCREEN WORKER FLOW WITH THESE SCREENS**
>
> 1. Worker welcome/onboarding: Apna Mistri identity; “Apne ilaqay mein kaam hasil karein”; “Naya account banayein” and “Login karein”.
> 2. Worker registration: naam, mobile number, CNIC (13 digits), password and confirm password. Explain in Roman Urdu that CNIC is required for admin verification and is not shown to customers. Show inline validation for duplicate phone, invalid phone, invalid 13-digit CNIC and password errors. Never show a real CNIC value.
> 3. Worker service/profile setup: select service category and Lahore area; add short experience/skills description; show profile completion without suggesting verification is complete.
> 4. Pending verification: prominent pending status and copy “Aap ki registration admin ki tasdeeq ka intezar kar rahi hai.” Explain “Tasdeeq mukammal honay tak aap booking receive nahi kar sakte.” Do not show Available toggle or accept-job controls.
> 5. Rejected verification: rejected status and fictional admin reason; Roman Urdu guidance to review details and contact support or resubmit only if policy supports it. Rejected workers cannot receive/accept bookings.
> 6. Approved worker home dashboard: greeting, profile summary, approved indicator, large Available/Busy control, today’s requests, active job and completed-job summary. If there is an active job, show Busy and explain why.
> 7. New booking request: service, customer-selected area, job description, request time and permitted contact/visit details. Show estimated price range as an estimate, not guaranteed payout. Provide “Booking qabool karein” and “Booking rad karein”.
> 8. Accepted booking/active job: booking status, service details and next step; Busy state visibly locked during active job; no second booking acceptance.
> 9. Job completion: “Kaam mukammal karein” action and confirmation dialog; explain that customer can rate after completion.
> 10. Booking history: new, active, completed and declined jobs with Roman Urdu status labels.
> 11. Ratings and trust score: score from 0–100, received customer ratings and completed-job count; explain ratings and upheld complaints can affect score. Worker cannot edit customer ratings.
> 12. Worker profile and subscription: profile, category, area, experience, account status, subscription status and expiry if available. Do not imply payment processing unless implemented.
>
> **IMPORTANT ROMAN URDU COPY**
> - “Aap ki registration tasdeeq ke liye bhej di gayi hai.”
> - “Aap filhal booking receive nahi kar sakte.”
> - “Kaam hasil karne ke liye Available karein.”
> - “Nayi booking aayi hai.”
> - “Booking qabool karein”
> - “Booking rad karein”
> - “Kaam mukammal karein”
> - “Aap abhi Busy hain kyun ke aik booking chal rahi hai.”
> - “Aap ka trust score”
> - “Aap ki pichli bookings”
>
> **IMPORTANT UI STATES**
> Include loading, empty, offline, validation-error, server-error, no-new-booking, pending-verification, rejected-verification, available, busy, booking-accepted, booking-declined and job-completed states.
>
> **NAVIGATION AND INTERACTION**
> - Use simple bottom navigation such as Home, Bookings, Ratings and Profile.
> - Make Available/Busy highly visible.
> - Hide or disable job acceptance until admin approval.
> - Prevent second booking acceptance while Busy or while an active booking exists.
> - Use confirmation dialogs for accept, decline and complete actions.
> - Keep copy short, respectful and easy to understand in Roman Urdu.
>
> **OUTPUT**
> Generate a coherent connected set of Android worker screens, not a collage and not a web dashboard. Maintain consistent reusable components. Prioritize Roman Urdu usability, worker task clarity, privacy and implementation feasibility.

**Tests to run**
- Review both Stitch outputs against the screen checklist.
- Verify customer booking submission is five steps or fewer after worker selection.
- Verify pending/rejected worker screens have no active job acceptance controls.
- Verify Roman Urdu is used consistently throughout worker screens.
- Check loading, empty, offline and error states.
- Review screen dimensions, touch targets, contrast and navigation.
- Have supervisor/team approve the generated screen flow.

**Optional Figma route**

If Stitch output needs cleanup, export/recreate only the affected screens or components in Figma. Use Figma for spacing, typography, component consistency, annotations or handoff only. Do not make Figma a mandatory dependency or repeat the entire design process unnecessarily.

**Exit condition**

Two reviewed Stitch design sets and a screen-to-feature checklist are ready for Flutter implementation. Figma is used only if a documented refinement need exists.

---

## Step 4 — Prepare Google Sheets seed-data workbooks

**Goal**

Prepare the Lahore area seed data and survey-rate dataset in Google Sheets, then export reviewed CSV files for the backend.

**Files to create**
- `tools/google_sheets/lahore_areas_template.csv`
- `tools/google_sheets/survey_rates_template.csv`
- `docs/data-dictionary.md`
- `server/data/seed/README.md`

**Google Sheets workbook A — Lahore areas**

Recommended columns:
- `area_id`
- `area_name`
- `latitude`
- `longitude`
- `neighbor_area_ids`
- `is_active`

Use a review tab for spelling, duplicates, coordinate plausibility and adjacency approval. Do not infer adjacency from distance alone; review neighbor relationships and document the rule.

**Google Sheets workbook B — survey_rates**

Recommended columns:
- `survey_id`
- `category_id`
- `area_id`
- `service_description`
- `quoted_price_pkr`
- `survey_date`
- `source_type`
- `notes`

Prepare observations for all seven categories. Mark synthetic development records clearly; never present synthetic records as actual market survey results.

**SRS requirements covered**
- Lahore areas with coordinates and neighbor lists.
- Survey rates for Random Forest training.
- Price range coverage for all seven categories.

**Tests to run**
- Validate required columns and data types.
- Check unique area IDs, valid coordinate ranges and valid neighbor references.
- Confirm all seven categories have survey observations.
- Detect missing, zero, negative and extreme prices for manual review.
- Export approved Sheets tabs as UTF-8 CSV.

**Exit condition**

Reviewed CSV seed files and data provenance notes are ready for database seeding and model training.

---

## Step 5 — Define the TCP NDJSON protocol

**Goal**

Define the message contract shared by Flutter clients, the admin web client and Python backend.

**Files to create**
- `docs/protocol.md`
- `server/app/protocol/message.py`
- `server/app/protocol/dispatcher.py`
- `tools/test_clients/protocol_smoke.py`

**SRS requirements covered**
- Python TCP socket communication.
- Newline-delimited JSON.
- Customer, worker and admin actions.
- Availability push updates.

**Implementation notes**
- Request envelope: `request_id`, `action`, `payload`.
- Response envelope: `request_id`, `success`, `data`, `error`.
- One UTF-8 JSON object per line.
- Buffer TCP input until newline; support fragmented and batched messages.
- Define authenticated server-push events for availability.
- Define schemas for authentication, areas, categories, search, pricing, bookings, ratings, complaints, admin and subscriptions.
- Set maximum message size, socket timeouts and error handling.

**Tests to run**
- Valid encode/decode.
- Fragmented and multiple messages in one receive buffer.
- Malformed JSON, missing fields, unknown actions and oversized messages.
- Correct request/response correlation.

**Exit condition**

A protocol smoke client exchanges messages with a server stub.

---

## Step 6 — Design and initialize SQLite database

**Goal**

Create the ten required core tables, foreign keys, constraints and indexes.

**Files to create**
- `server/app/database/schema.sql`
- `server/app/database/connection.py`
- `server/app/database/init_db.py`
- `server/app/database/seed_db.py`
- `docs/database-schema.md`

**Ten core tables**
1. `users`
2. `worker_profiles`
3. `areas`
4. `job_categories`
5. `bookings`
6. `ratings`
7. `complaints`
8. `survey_rates`
9. `subscriptions`
10. `event_logs`

**SRS requirements covered**
- SQLite database with ten tables.
- Unique phone and 13-digit CNIC validation support.
- Worker verification states.
- Bookings, ratings, complaints, survey rates, subscriptions and event logs.

**Tests to run**
- Initialize an empty database.
- Confirm all ten tables exist.
- Test foreign keys, uniqueness and check constraints.
- Test invalid CNIC input at service validation boundary.
- Run seeding twice without duplicate rows.

**Exit condition**

Database initialization and deterministic seed scripts pass.

---

## Step 7 — Build Python threaded TCP server

**Goal**

Implement a central Python TCP server that handles concurrent client connections and NDJSON messages.

**Files to create**
- `server/app/server.py`
- `server/app/connection_handler.py`
- `server/app/config.py`
- `server/tests/test_server.py`

**SRS requirements covered**
- Central Python threaded TCP socket server.
- NDJSON protocol.
- Concurrent Android and admin client connections.

**Tests to run**
- Multiple concurrent simulated clients.
- Fragmented and batched messages.
- Abrupt disconnects and reconnects.
- Malformed requests do not crash the server.
- Graceful shutdown and socket cleanup.

**Exit condition**

The server handles concurrent protocol-smoke clients reliably.

---

## Step 8 — Implement authentication, validation and authorization

**Goal**

Implement secure sign-up/sign-in and server-side role authorization.

**Files to create**
- `server/app/security/passwords.py`
- `server/app/security/validators.py`
- `server/app/security/auth.py`
- `server/app/handlers/auth_handler.py`
- `server/app/services/auth_service.py`
- `server/tests/test_auth.py`

**SRS requirements covered**
- Customer and worker sign-up/sign-in.
- Role-based permissions.
- Duplicate phone and 13-digit CNIC validation.
- Pending worker verification.
- No plaintext passwords and private CNIC handling.

**Tests to run**
- Register customer and worker.
- Reject duplicate normalized phone and CNIC.
- Reject malformed CNIC.
- Verify database stores password hashes only.
- Verify customer cannot execute admin actions.
- Verify pending/rejected workers are not searchable.

**Exit condition**

Authentication and authorization tests pass.

---

## Step 9 — Create shared Flutter Android project

**Goal**

Set up the shared Flutter/Dart codebase with distinct customer and worker Android entry points/build flavors.

**Files to create**
- `android_app/pubspec.yaml`
- `android_app/lib/main_customer.dart`
- `android_app/lib/main_worker.dart`
- `android_app/lib/app/customer_app.dart`
- `android_app/lib/app/worker_app.dart`
- `android_app/lib/core/network/tcp_client.dart`
- `android_app/lib/core/network/message_codec.dart`
- `android_app/lib/core/config/app_config.dart`
- `android_app/lib/shared/widgets/`
- `android_app/test/`

**SRS requirements covered**
- Android app project.
- Shared Flutter/Dart codebase.
- Separate customer and worker experiences.
- TCP JSON communication.

**Tests to run**
- `flutter pub get`
- `flutter analyze`
- `flutter test`
- Launch both entry points on Android emulator.
- Verify a Flutter client exchanges messages with the Python server.
- Verify emulator and physical-device server host configuration.

**Exit condition**

Both Android app shells launch and connect to the backend.

---

## Step 10 — Implement customer Android authentication and home

**Goal**

Build customer registration, sign-in, service discovery and area selection screens using the approved Stitch design.

**Files to create**
- `android_app/lib/features/auth/`
- `android_app/lib/features/customer/home/`
- `android_app/lib/features/customer/areas/`
- `android_app/lib/features/customer/categories/`

**SRS requirements covered**
- Customer sign-up/sign-in.
- Role-based customer screens.
- Seven service categories.
- Lahore area selection.

**Tests to run**
- Widget tests for validation and navigation.
- Customer registration/login integration test.
- Worker session cannot enter customer flow.
- Category and area data load from backend.

**Exit condition**

Customer can register, sign in, choose an area and select a service category.

---

## Step 11 — Implement worker Android onboarding and Roman Urdu UI

**Goal**

Build worker registration, profile setup, pending/rejected/approved verification states and worker navigation using the approved Stitch design.

**Files to create**
- `android_app/lib/features/worker/onboarding/`
- `android_app/lib/features/worker/verification/`
- `android_app/lib/features/worker/profile/`
- `android_app/lib/shared/localization/`
- `android_app/assets/translations/worker_ur.json`

**SRS requirements covered**
- Worker Android screens and flows.
- Roman Urdu worker UI.
- Phone/CNIC validation.
- Pending until admin approval.
- Rejected workers cannot accept bookings.

**Tests to run**
- Worker registration creates pending status.
- Pending/rejected worker cannot accept jobs.
- Approved worker can reach home.
- Roman Urdu labels fit Android screen sizes.
- Validation errors do not expose private information.

**Exit condition**

Worker onboarding and verification flow works end-to-end on Android.

---

## Step 12 — Implement administrator authentication and worker verification

**Goal**

Build admin login and the first web dashboard module for worker approval/rejection.

**Files to create**
- `admin_dashboard/README.md`
- `admin_dashboard/src/pages/Login/`
- `admin_dashboard/src/pages/WorkerVerification/`
- `admin_dashboard/src/services/`
- `server/app/handlers/admin_worker_handler.py`
- `server/app/services/worker_verification_service.py`
- `server/tests/test_worker_verification.py`

**SRS requirements covered**
- Administrator role.
- Worker verification and rejection.
- Only approved workers appear in customer search.

**Implementation note**

Browser JavaScript cannot open arbitrary raw TCP sockets. Use a narrowly scoped WebSocket-to-TCP bridge if the dashboard runs in a normal browser. The bridge forwards NDJSON to the same Python TCP backend; it must not become a second business-logic backend.

**Tests to run**
- Admin login and permissions.
- Approve worker and verify search eligibility.
- Reject worker and verify exclusion.
- Non-admin cannot approve workers.
- Decision is recorded in event logs.

**Exit condition**

Admin can approve/reject workers and the Android worker app reflects the decision.

---

## Step 13 — Implement Lahore area graph and KD-tree worker matching

**Goal**

Search same-area workers first, then approved adjacent areas, using KD-tree proximity and trust as the secondary ranking criterion.

**Files to create**
- `server/app/matching/area_graph.py`
- `server/app/matching/kdtree_index.py`
- `server/app/matching/worker_matcher.py`
- `server/app/services/worker_search_service.py`
- `server/tests/test_worker_matching.py`

**SRS requirements covered**
- Lahore coordinates and neighbor lists.
- Same-area then adjacent-area search.
- KD-tree and adjacency graph.
- Distance-first, trust-second ranking.
- Never show pending/rejected workers.

**Tests to run**
- Same-area priority and adjacent-area fallback.
- Only configured neighbors are included.
- Pending/rejected workers never appear.
- Busy workers excluded from bookable results.
- CNIC absent from search response.
- Search completes within three seconds with 30 test workers.

**Exit condition**

Matching tests pass and performance target is met in the documented test environment.

---

## Step 14 — Train Random Forest fair-price model

**Goal**

Train a RandomForestRegressor from approved survey rates and return a fair price range for all seven categories.

**Files to create**
- `server/app/pricing/data_loader.py`
- `server/app/pricing/train_model.py`
- `server/app/pricing/predict.py`
- `server/app/pricing/range_calculator.py`
- `server/data/models/price_model.pkl`
- `server/tests/test_pricing.py`
- `docs/pricing-methodology.md`

**SRS requirements covered**
- `survey_rates` training data.
- RandomForestRegressor.
- Saved `price_model.pkl`.
- Price range for all seven categories.

**Tests to run**
- Train from clean CSV.
- Load model after restart.
- All seven categories return valid low/high PKR values.
- Low value is not greater than high value.
- Reject invalid categories and handle missing model safely.
- Report MAE and category-wise error.
- Ensure synthetic data is labelled as synthetic.

**Exit condition**

Pricing endpoint returns a documented range for every category.

---

## Step 15 — Implement 0–100 trust score

**Goal**

Implement an explainable, repeatable score recalculated after completed-job ratings and upheld complaints.

**Files to create**
- `server/app/trust/score_calculator.py`
- `server/app/trust/recompute.py`
- `server/app/services/trust_service.py`
- `docs/trust-score-methodology.md`
- `server/tests/test_trust_score.py`

**SRS requirements covered**
- Trust score 0–100.
- Recompute after completed-job rating.
- Recompute after upheld complaint.
- Trust as secondary ranking criterion.

**Tests to run**
- Baseline score.
- High/low rating effect.
- Upheld complaint penalty.
- Not-upheld complaint has no penalty.
- Same event cannot be applied twice.
- Score always remains within 0–100.

**Exit condition**

Trust score is documented, deterministic and tested.

---

## Step 16 — Implement booking request, accept and decline

**Goal**

Implement the full customer-to-worker booking lifecycle in both Android apps.

**Files to create**
- `server/app/services/booking_service.py`
- `server/app/handlers/booking_handler.py`
- `server/app/repositories/booking_repository.py`
- `android_app/lib/features/customer/booking/`
- `android_app/lib/features/worker/job_requests/`
- `server/tests/test_booking_lifecycle.py`

**SRS requirements covered**
- Booking request, accept and decline.
- Customer and worker Android flows.
- Five-step booking target.
- No double-booking.

**Tests to run**
- Create, accept and decline booking.
- Pending/rejected worker cannot accept.
- Concurrent requests: only one active booking per worker.
- Busy worker cannot be booked.
- Customer flow is five steps or fewer after worker selection.

**Exit condition**

Booking lifecycle works end-to-end and concurrency tests pass.

---

## Step 17 — Implement Available/Busy broadcasting

**Goal**

Synchronize worker availability to connected clients and lock Busy state during active jobs.

**Files to create**
- `server/app/services/availability_service.py`
- `server/app/protocol/events.py`
- `android_app/lib/core/network/event_stream.dart`
- `android_app/lib/features/worker/availability/`
- `android_app/lib/features/customer/search/`
- `server/tests/test_availability_sync.py`

**SRS requirements covered**
- Available/Busy status.
- Broadcast within two seconds.
- Refuse second booking for Busy worker.

**Tests to run**
- Worker change is visible to customer client.
- End-to-end update completes within two seconds in documented test environment.
- Reconnect resynchronizes current status.
- Second booking while Busy is refused.
- Active booking prevents manual Available transition.

**Exit condition**

Availability target is met under the agreed test setup.

---

## Step 18 — Implement job completion, ratings and trust update

**Goal**

Allow assigned worker to complete a job and the customer to rate it from one to five stars.

**Files to create**
- `server/app/services/completion_service.py`
- `server/app/services/rating_service.py`
- `server/app/handlers/rating_handler.py`
- `android_app/lib/features/worker/job_completion/`
- `android_app/lib/features/customer/ratings/`
- `server/tests/test_ratings_and_completion.py`

**SRS requirements covered**
- Job completion.
- Rating 1–5.
- Trust score changes after rating.
- Event logging and availability release.

**Tests to run**
- Only assigned worker completes booking.
- Only associated customer rates completed booking.
- Reject rating before completion or outside 1–5.
- Prevent duplicate rating.
- Verify trust score recalculation.
- Verify event log entries.

**Exit condition**

Completion and rating lifecycle passes.

---

## Step 19 — Implement complaints and admin resolution

**Goal**

Allow customers to submit complaints and administrators to resolve them with an upheld/not-upheld decision.

**Files to create**
- `server/app/services/complaint_service.py`
- `server/app/handlers/complaint_handler.py`
- `admin_dashboard/src/pages/Complaints/`
- `android_app/lib/features/customer/complaints/`
- `server/tests/test_complaints.py`

**SRS requirements covered**
- Complaints.
- Admin complaint resolution.
- Trust-score update after upheld complaint.
- Event logging.

**Tests to run**
- Submit complaint linked to eligible booking.
- Admin sees and resolves complaint.
- Upheld complaint applies penalty once.
- Not-upheld complaint applies no penalty.
- Unauthorized users cannot view another customer's complaint.

**Exit condition**

Complaint lifecycle and score integration pass.

---

## Step 20 — Complete administrator dashboard

**Goal**

Build the admin web dashboard for verification, complaints, area/category management, model retraining, subscriptions and operational dashboards.

**Files to create**
- `admin_dashboard/src/pages/Dashboard/`
- `admin_dashboard/src/pages/Workers/`
- `admin_dashboard/src/pages/Areas/`
- `admin_dashboard/src/pages/Categories/`
- `admin_dashboard/src/pages/ModelTraining/`
- `admin_dashboard/src/pages/Subscriptions/`
- `admin_dashboard/src/components/`
- `server/app/handlers/admin_dashboard_handler.py`
- `server/app/services/admin_service.py`

**SRS requirements covered**
- Worker verification.
- Complaint resolution.
- Area/category management.
- Model retraining.
- Dashboards and subscriptions.

**Tests to run**
- Admin can open all dashboard modules.
- Non-admin denied.
- Area/category changes persist.
- Retraining reports success/failure and safely saves artifact.
- Dashboard counts reconcile with database.
- CNIC is not unnecessarily exposed.

**Exit condition**

All required admin functions work and are protected.

---

## Step 21 — Implement worker subscriptions

**Goal**

Implement subscription records and the agreed worker subscription lifecycle.

**Files to create**
- `server/app/services/subscription_service.py`
- `server/app/handlers/subscription_handler.py`
- `android_app/lib/features/worker/subscriptions/`
- `admin_dashboard/src/pages/Subscriptions/`
- `server/tests/test_subscriptions.py`

**SRS requirements covered**
- Subscriptions table.
- Worker subscription view.
- Admin subscription management.

**Tests to run**
- Admin creates/updates subscription.
- Worker sees only own subscription.
- Expired/inactive subscription is handled by policy.
- Unauthorized subscription changes are rejected.

**Exit condition**

Subscription workflow is demonstrable. If payment is not implemented, subscriptions are clearly marked admin-managed/demo records.

---

## Step 22 — Implement event logging and weekly summary

**Goal**

Record important events and generate a weekly admin summary.

**Files to create**
- `server/app/logging/event_logger.py`
- `server/app/services/weekly_summary_service.py`
- `server/app/handlers/admin_event_handler.py`
- `admin_dashboard/src/pages/Reports/`
- `server/tests/test_event_logging.py`

**SRS requirements covered**
- Event logs.
- Weekly summary.
- Admin reporting.

**Tests to run**
- Registration, verification, availability, booking, rating, trust, complaint, model and subscription actions create events.
- Sensitive fields are excluded.
- Weekly date boundaries are correct.
- Summary reconciles with source data.
- Only admins can access logs.

**Exit condition**

Admin can view event history and weekly summary.

---

## Step 23 — Full integration, security, performance and usability testing

**Goal**

Validate the complete Android, admin, backend, database and ML solution against every acceptance criterion.

**Files to create**
- `docs/testing-plan.md`
- `docs/test-results.md`
- `server/tests/integration/`
- `android_app/integration_test/`
- `admin_dashboard/tests/e2e/`
- `tools/test_clients/load_test.py`

**SRS requirements covered**

All SRS features and acceptance criteria.

**Tests to run**
1. Booking request in five steps or fewer.
2. Search completes within three seconds with 30 workers.
3. Price range exists for all seven categories.
4. Available/Busy update reaches connected customer within two seconds in the test setup.
5. Busy/active worker's second booking is refused, including concurrent requests.
6. Trust score changes after a valid completed-job rating.
7. Upheld complaint changes trust score exactly once.
8. Admin can verify/reject workers, resolve complaints and open dashboards.
9. Roman Urdu worker UI passes task-based usability testing.
10. Database and logs contain no plaintext passwords.
11. Customer-facing responses never expose CNIC.
12. Pending/rejected workers never appear in search.
13. TCP malformed input, oversized messages, disconnect and reconnect tests pass.
14. Android tests run on emulator and, if available, a physical Android device.
15. Regression tests pass after fixes.

**Exit condition**

Every acceptance criterion is marked pass, fail with explanation, or approved limitation. Critical privacy, authorization and booking-integrity failures must be fixed before release.

---

## Step 24 — Android release builds and final handover

**Goal**

Prepare installable customer and worker APKs, admin dashboard, backend setup and final FYP documentation.

**Files to create**
- `docs/deployment-guide.md`
- `docs/user-manual-customer.md`
- `docs/user-manual-worker.md`
- `docs/admin-manual.md`
- `docs/final-test-report.md`
- `release/README.md`

**SRS requirements covered**
- Complete customer and worker Android apps.
- Admin dashboard.
- Backend, ML, privacy and acceptance requirements.
- Final handover.

**Release activities**
- Build customer APK using `main_customer.dart`.
- Build worker APK using `main_worker.dart`.
- Install both APKs on clean Android emulator/device.
- Configure backend host/port for demonstration.
- Back up SQLite database and model artifact.
- Document seed-data import, server startup and dashboard startup.
- Include Stitch design links and, only if used, optional Figma refinement links.
- Include architecture, ER diagram, protocol, ML evaluation, trust-score formula and acceptance test evidence.
- Prepare live demo for customer, worker and admin flows.
- Remove all real personal data, secrets and credentials from repository.

**Tests to run**
- Install both release APKs.
- Complete booking, acceptance, completion and rating demo.
- Verify admin approval and complaint resolution.
- Verify pricing model loads in deployment environment.
- Restore database from backup.
- Run final acceptance checklist.

**Exit condition**

The team can reproduce and demonstrate the complete project from the handover instructions.

---

## Suggested team division

| Workstream | Responsibilities | Steps |
|---|---|---|
| Mobile/UI | Stitch design, optional Figma cleanup, Flutter customer/worker screens | 3, 9–11, 16–18, 21 |
| Backend | TCP server, protocol, SQLite, auth, booking and complaints | 5–8, 12, 16–19 |
| Data/ML | Google Sheets, Lahore seed data, KD-tree, Random Forest and trust score | 4, 13–15 |
| Admin/integration | Web dashboard, reports, integration and QA | 12, 19–24 |

Workstreams can be combined for a small team. Integrate continuously using the shared protocol and test database; do not wait until the final phase.

## Final acceptance checklist

- [ ] Customer Android app builds and installs.
- [ ] Worker Android app builds and installs.
- [ ] Both apps share one Flutter/Dart codebase.
- [ ] Google Stitch customer and worker design sets are reviewed.
- [ ] Figma is used only if Stitch output needs optional refinement.
- [ ] Worker UI is usable in Roman Urdu.
- [ ] Google Sheets exports provide Lahore areas and survey-rate CSV seed data.
- [ ] Backend is Python threaded TCP socket server using NDJSON.
- [ ] SQLite contains the ten required core tables.
- [ ] Passwords are hashed and CNIC is not exposed to customers.
- [ ] Pending/rejected workers never appear in customer search.
- [ ] Same-area then adjacent-area matching uses adjacency graph and KD-tree.
- [ ] Search is <=3 seconds for 30 workers in the test setup.
- [ ] Random Forest model is saved as `price_model.pkl`.
- [ ] All seven categories return a price range.
- [ ] Trust score remains within 0–100 and updates after ratings/upheld complaints.
- [ ] Booking request takes <=5 steps after worker selection.
- [ ] Busy/active worker cannot receive a second booking.
- [ ] Availability updates synchronize within <=2 seconds in the test setup.
- [ ] Admin can verify workers, resolve complaints, manage areas/categories, retrain model and view dashboards.
- [ ] Event logs and weekly summary work.
- [ ] Final test report and handover instructions are complete.
