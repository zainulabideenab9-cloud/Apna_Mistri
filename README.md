<h1 align="center">Apna Mistri</h1>

<p align="center">Trusted Lahore home services, transparent estimates, and accountable bookings.</p>


<p align="center">
  <img src="https://img.shields.io/badge/Flutter-3.38.5-02569B?logo=flutter&logoColor=white" alt="Flutter" />
  <img src="https://img.shields.io/badge/Dart-3.x-0175C2?logo=dart&logoColor=white" alt="Dart" />
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/SQLite-database-003B57?logo=sqlite&logoColor=white" alt="SQLite" />
  <a href="https://github.com/zainulabideenab9-cloud/Apna_Mistri/actions/workflows/build-apk.yml">
    <img src="https://github.com/zainulabideenab9-cloud/Apna_Mistri/actions/workflows/build-apk.yml/badge.svg" alt="GitHub Actions build status" />
  </a>
</p>

**Apna Mistri** is an Android-first, location-based home-services marketplace for Lahore, Pakistan. It connects customers with verified service workers for electrician, plumber, AC technician, motor mechanic, carpenter, painter and general technician services.

The project includes two Android app experiences built from one shared Flutter/Dart codebase, an administrator web dashboard and a central Python TCP socket backend.

## App Preview

Customer home page and booking flow:

![Apna Mistri home page](android_app/assets/images/customer-flow.png)

Worker home in Roman Urdu:

![Apna Mistri worker home](android_app/assets/images/worker-flow.png)

## Features

| Feature | Description |
|---|---|
| Verified workers | Discover approved service workers in the same or configured adjacent Lahore areas. |
| Fair-price estimate | View PKR price ranges estimated from the pricing model and available survey data. |
| Trust score | Review worker trust scores based on ratings, completed jobs and upheld complaints. |
| Booking lifecycle | Create, accept, decline, start, complete and cancel service bookings. |
| Roman Urdu worker app | Worker onboarding, verification status, availability and booking actions in Roman Urdu. |
| Admin dashboard | Verify workers, resolve complaints, manage areas/categories, retrain pricing and review reports. |
| Event audit log | Record key backend events for operational auditing and troubleshooting. |

## 1. Project interfaces

| Role | Platform | Main features |
|---|---|---|
| Customer | Android app (Flutter) | Sign up/sign in, choose Lahore area, search verified workers, view price estimates, book, rate and complain |
| Worker | Android app (Flutter, Roman Urdu) | Register, await admin verification, manage Available/Busy state, accept/decline bookings, complete jobs and view trust score |
| Administrator | Web dashboard | Verify workers, resolve complaints, manage areas/categories, retrain pricing model, manage subscriptions and view reports |

The customer and worker apps share reusable Flutter code, networking and design components but have separate role-based navigation and Android build outputs.

## 2. Design workflow: Google Stitch first

Google Stitch is the **primary UI design tool** for the customer and worker Android apps.

1. Generate the customer booking flow in Google Stitch using `docs/stitch/customer-prompt.md`.
2. Generate the worker Roman Urdu home and booking flow as a separate Stitch task using `docs/stitch/worker-prompt.md`.
3. Review the connected screens, navigation, Android dimensions, accessibility, validation and error states.
4. Iterate in Stitch until the screens meet the SRS.
5. Record design links and export/handoff notes in `docs/stitch/design-link.md`.
6. Use Figma only as an optional route if Stitch output needs refinement, component cleanup, annotations or more detailed handoff. Figma is not mandatory.
7. Implement the approved screens in Flutter. Stitch output is the design reference; the Flutter app is the functional deliverable.

## 3. Technology stack

| Layer | Technology | Purpose |
|---|---|---|
| Android apps | Flutter, Dart | Shared customer and worker Android codebase |
| Primary UI design | Google Stitch | Generate Android customer and worker screen flows |
| Optional design refinement | Figma | Cleanup/refinement only if needed |
| Admin dashboard | Web frontend (choose React or another small web stack) | Admin operations and reporting |
| Backend | Python 3, threaded TCP sockets | Central server and business logic |
| Protocol | Newline-delimited JSON (NDJSON) | TCP request/response and server events |
| Database | SQLite | Ten core relational tables |
| Matching | KD-tree + adjacency graph | Same-area then adjacent-area worker discovery |
| Pricing | scikit-learn RandomForestRegressor | Fair price estimation |
| Model persistence | joblib/pickle | Save model as `price_model.pkl` |
| Data preparation | Google Sheets, CSV | Survey rates and Lahore area seed data |
| Testing | pytest, Flutter tests, admin tests | Unit, integration and acceptance tests |

Do not replace the SRS backend with REST, Firebase or another backend platform. A narrowly scoped WebSocket-to-TCP bridge may be required for a normal browser-based admin dashboard because browser JavaScript cannot open arbitrary raw TCP sockets. The bridge must forward messages to the same Python TCP server; business logic remains in Python.

## 4. Repository structure

<details>
<summary>Show repository structure</summary>


```text
apna-mistri/
├── README.md
├── .gitignore
├── docs/
│   ├── implementation-plan.md
│   ├── repository-structure.md
│   ├── architecture.md
│   ├── protocol.md
│   ├── database-schema.md
│   ├── requirements.md
│   ├── acceptance-matrix.md
│   ├── data-dictionary.md
│   ├── pricing-methodology.md
│   ├── trust-score-methodology.md
│   ├── testing-plan.md
│   └── stitch/
│       ├── design-link.md
│       ├── customer-prompt.md
│       ├── worker-prompt.md
│       └── ui-review-checklist.md
├── android_app/
│   ├── pubspec.yaml
│   ├── lib/
│   │   ├── main_customer.dart
│   │   ├── main_worker.dart
│   │   ├── app/
│   │   ├── core/
│   │   ├── data/
│   │   ├── features/
│   │   │   ├── auth/
│   │   │   ├── customer/
│   │   │   └── worker/
│   │   └── shared/
│   ├── assets/
│   │   └── translations/
│   ├── test/
│   ├── integration_test/
│   └── android/
├── admin_dashboard/
│   ├── README.md
│   ├── package.json
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── services/
│   │   └── styles/
│   └── tests/
├── server/
│   ├── requirements.txt
│   ├── app/
│   │   ├── server.py
│   │   ├── connection_handler.py
│   │   ├── config.py
│   │   ├── protocol/
│   │   ├── handlers/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── matching/
│   │   ├── pricing/
│   │   ├── trust/
│   │   ├── database/
│   │   ├── security/
│   │   └── logging/
│   ├── data/
│   │   ├── seed/
│   │   │   ├── lahore_areas.csv
│   │   │   ├── job_categories.csv
│   │   │   └── survey_rates.csv
│   │   └── models/
│   │       └── price_model.pkl
│   ├── scripts/
│   └── tests/
└── tools/
    ├── google_sheets/
    │   ├── lahore_areas_template.csv
    │   └── survey_rates_template.csv
    └── test_clients/
```

</details>

## 5. Prerequisites

- Flutter SDK and Dart SDK (stable compatible versions)
- Android Studio and Android SDK
- Android emulator or Android test device
- Python 3.11+ (use one consistent version across the team)
- Git
- Google account for Google Stitch and Google Sheets
- Node.js if required by the chosen admin dashboard framework
- Figma account only if optional design refinement is needed

Check setup:

```bash
flutter doctor
flutter devices
python --version
```

## 6. Getting started

### 6.1 Clone

```bash
git clone <your-repository-url>
cd apna-mistri
```

### 6.2 Backend setup

```bash
cd server
python -m venv .venv
```

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

Install packages and initialize the database:

```bash
pip install -r requirements.txt
python -m app.database.init_db
python -m app.database.seed_db
```

Start the TCP server:

```bash
python -m app.server
```

The server should print its configured host and port. Android emulator commonly reaches the host computer through `10.0.2.2`, not its own `localhost`. A physical phone must use the development computer's reachable LAN IP. Do not expose the development server publicly without firewall and security configuration.

### 6.3 Customer Android app

```bash
cd android_app
flutter pub get
flutter run -t lib/main_customer.dart
```

### 6.4 Worker Android app

```bash
cd android_app
flutter pub get
flutter run -t lib/main_worker.dart
```

Build separate APKs:

```bash
flutter build apk --release -t lib/main_customer.dart
flutter build apk --release -t lib/main_worker.dart
```

### 6.5 Administrator dashboard

Follow `admin_dashboard/README.md` after selecting the web framework. Configure its connection to the Python TCP backend through the documented WebSocket-to-TCP bridge if running in a standard browser. The browser frontend must not connect directly to SQLite.

## 7. Google Sheets data preparation

Create two Google Sheets workbooks and keep their approved exports in `server/data/seed/`.

### Lahore areas workbook

Columns:
- `area_id`
- `area_name`
- `latitude`
- `longitude`
- `neighbor_area_ids`
- `is_active`

Validate unique IDs, coordinate ranges, spelling and neighbor references. Review adjacency manually and document the rule.

### Survey rates workbook

Columns:
- `survey_id`
- `category_id`
- `area_id`
- `service_description`
- `quoted_price_pkr`
- `survey_date`
- `source_type`
- `notes`

Collect/prepare observations for all seven categories. Label synthetic development data clearly. Export reviewed sheets as UTF-8 CSV. Do not include personal identifiers or private contact details.

## 8. TCP NDJSON protocol

<details>
<summary>Show wire protocol details</summary>


Every request and response is one UTF-8 JSON object terminated by newline (`\\n`). TCP is a byte stream: clients must buffer bytes until a complete newline-delimited message is received.

Example request:

```json
{"request_id":"req-001","action":"auth.login","payload":{"phone":"03000000000","password":"example"}}
```

Example response:

```json
{"request_id":"req-001","success":true,"data":{"user_id":12,"role":"customer"},"error":null}
```

Protocol requirements:
- Include `request_id` in each request and echo it in the response.
- Validate message size, JSON shape, action and payload types.
- Return consistent error envelopes; never expose stack traces or secrets.
- Add socket timeouts, connection limits and graceful shutdown.
- Define authenticated server-push events for availability updates.
- Reconnect and request a fresh state snapshot after disconnect.
- Define every action and event in `docs/protocol.md`.

</details>

## 9. SQLite database

The ten SRS core tables are:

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

Use foreign keys, indexes, `NOT NULL`, `CHECK` and `UNIQUE` constraints where appropriate. Enable SQLite foreign-key enforcement on each connection.

Hash passwords with Argon2id or bcrypt. Never store plaintext passwords. Validate normalized phone numbers and exactly 13-digit CNIC values on the server. Restrict CNIC access to authorized verification workflows and never return it in customer-facing responses.

Booking creation and availability changes must be transactional. Enforce one active booking per worker in the backend/database, not only in Flutter.

## 10. Worker matching

1. Resolve customer's selected Lahore area.
2. Search verified/approved workers in the same area first.
3. If results are insufficient, include only configured adjacent areas.
4. Use KD-tree geographic distance to rank eligible candidates.
5. Use trust score as the secondary ranking criterion.
6. Exclude pending/rejected workers and Busy workers from bookable results.
7. Return only public worker fields; never include CNIC.
8. Target <=3 seconds for 30 workers in the documented acceptance environment.

Recommended tie-breaker: distance ascending, trust score descending, stable worker ID ascending.

## 11. Random Forest pricing

- Load reviewed `survey_rates.csv`.
- Validate categories, areas, dates and prices.
- Train a `RandomForestRegressor` using a reproducible split and fixed seed.
- Evaluate MAE and category-wise error.
- Save model as `server/data/models/price_model.pkl`.
- Return a low/high range using a documented validation-error or approved survey-statistics method.
- If data is sparse or model unavailable, use a clearly labelled fallback based on approved survey statistics.
- Do not present synthetic data as real market research.
- All seven categories must return a valid range in acceptance tests.

## 12. Trust score

Maintain a documented score from 0 to 100. Agree the formula with the supervisor before coding. Define rating normalization, treatment of limited history, upheld-complaint penalty, score bounds and idempotency. Recompute after a completed-job rating and an upheld complaint. A rating or complaint event must not be applied twice.

## 13. Security and privacy

- Hash passwords with Argon2id or bcrypt and unique salts.
- Never store/log plaintext passwords.
- Validate phone and 13-digit CNIC on the server.
- Never expose CNIC to customers.
- Enforce admin authorization server-side.
- Use parameterized SQL.
- Validate JSON and cap message size.
- Do not log passwords, CNIC, tokens or private documents.
- Use TLS or a protected tunnel outside a trusted local test network; raw TCP alone does not encrypt traffic.
- Keep secrets and environment-specific configuration out of Git.

## 14. Acceptance criteria

| Requirement | Test |
|---|---|
| Booking in <=5 steps | Record customer journey from worker selection to request submission |
| Search <=3 seconds with 30 workers | Timed integration test in documented environment |
| Price range for all seven categories | Category-by-category endpoint assertions |
| Available/Busy sync <=2 seconds | Two-client event propagation test |
| Second booking refused for Busy worker | Concurrent booking test; only one active booking |
| Trust score changes after rating | Complete job, rate it and verify score update |
| Admin can verify workers | Admin approval/rejection integration test |
| Admin can resolve complaints | Complaint lifecycle test |
| Admin dashboards open | Smoke test all dashboard pages |
| Roman Urdu worker UI usable | Task-based usability test |
| No plaintext passwords | Inspect database and logs |
| CNIC hidden from customers | Inspect API responses and app screens |
| Pending/rejected workers hidden | Search endpoint tests |

Suggested commands:

```bash
# Backend
cd server
pytest -q

# Flutter
cd ../android_app
flutter analyze
flutter test

# Admin dashboard (depending on selected framework)
cd ../admin_dashboard
npm test
```

## 15. Suggested milestones

| Milestone | Steps | Demonstrable result |
|---|---:|---|
| Requirements and design | 1–4 | Requirements, Stitch designs and Google Sheets templates |
| Backend foundation | 5–8 | Protocol, SQLite, server and secure auth |
| Android foundation | 9–12 | Customer/worker Android flows and admin verification |
| Matching and intelligence | 13–15 | KD-tree, price model and trust score |
| Marketplace workflows | 16–19 | Booking, availability, completion, ratings and complaints |
| Admin and quality | 20–23 | Admin dashboard, subscriptions, reports and acceptance tests |
| Release | 24 | Android APKs and final handover |

## 16. Project documentation

- `docs/implementation-plan.md` — full 24-step build sequence.
- `docs/architecture.md` — system boundaries and data flow.
- `docs/protocol.md` — NDJSON request/response contract.
- `docs/database-schema.md` — ten tables, constraints and indexes.
- `docs/stitch/customer-prompt.md` — exact customer Google Stitch prompt.
- `docs/stitch/worker-prompt.md` — exact worker Roman Urdu Google Stitch prompt.
- `docs/stitch/design-link.md` — generated Stitch links and handoff notes.
- `docs/testing-plan.md` — unit, integration, performance and acceptance tests.

---

**Apna Mistri — Find trusted local help, with transparent estimates and accountable service.**
