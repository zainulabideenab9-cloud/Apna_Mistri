# Apna Mistri Admin Dashboard (Chunk 12)

## Architecture

The administrator interface is plain HTML, CSS and vanilla JavaScript in
`admin_dashboard/`. It is served by `server/app/http_bridge.py`, which uses
only Python's standard library (`http.server`, `json`, `pathlib`, and related
modules).

The bridge creates one shared `Dispatcher` and forwards each `POST /api`
request to `Dispatcher.dispatch(request)`. It does not duplicate
authentication, role checks, business rules, database queries or service
logic. The dispatcher remains responsible for requiring an authenticated
administrator for `admin.*` actions.

Wire request format:

```json
{
  "request_id": "dashboard-1",
  "action": "admin.dashboard.summary",
  "payload": {
    "token": "session-token"
  }
}
```

The session token is placed inside `payload.token`, matching the existing
backend protocol. The bridge returns the dispatcher's response JSON without
changing its success/error shape.

HTTP endpoints:
- `GET /` — dashboard HTML.
- `GET /app.js` — dashboard JavaScript.
- `GET /styles.css` — dashboard styles.
- `POST /api` — dispatcher request/response forwarding.

The bridge binds to `127.0.0.1:8080` by default. Set
`APNA_MISTRI_BRIDGE_PORT` to change the port. Request bodies above 64 KB are
rejected; malformed JSON returns `INVALID_JSON`.

## Actions used by the dashboard

| Action | Purpose |
|---|---|
| `auth.login` | Sign in and obtain a session token |
| `auth.logout` | End the current dispatcher session |
| `admin.dashboard.summary` | Platform count summary |
| `admin.workers.list` | List workers, optionally filtered by verification status |
| `admin.workers.approve` | Approve a pending worker |
| `admin.workers.reject` | Reject a pending worker with a reason |
| `admin.complaints.list` | List complaints, optionally filtered by status |
| `admin.complaints.resolve` | Resolve a complaint with a decision and note |
| `admin.reports.weekly_summary` | Load the weekly activity report |
| `admin.model.retrain` | Trigger price-model retraining |
| `admin.events.list` | Read recent sanitized event records |

The dashboard does not expose worker full CNIC values. The worker list uses
only the backend's `cnic_masked` field.

## Worker verification workflow

1. Sign in with an administrator account. If the authenticated account role
   is not `administrator`, the page rejects the login and does not enter the
   dashboard.
2. Review the worker list. The filter supports All, Pending, Approved and
   Rejected.
3. Pending workers can be approved or rejected. Rejecting asks for a reason;
   backend validation and active-booking restrictions remain authoritative.
4. Refresh the dashboard to see updated verification and summary counts.

## Complaints, reporting and pricing

The complaints table supports status filtering. The resolution form accepts
the backend decision strings `Upheld` or `NotUpheld`, plus an optional
resolution note. The weekly summary and event log are displayed as formatted
JSON so new response fields remain visible without frontend schema changes.
The retrain button calls the backend action and displays its result or
backend error message. Training-data eligibility and model behavior remain
the responsibility of the existing pricing service.

## Running

From the `server/` directory:

```bash
python -c "from app.database.connection import initialize_schema; from app.database.seed_db import seed_database; initialize_schema(); seed_database()"
python -m app.http_bridge
```

Then open <http://127.0.0.1:8080/>. Administrator accounts must be provisioned
directly in the database using the project's password-hashing conventions;
public registration cannot create administrator accounts.

The bridge is a localhost development tool. Do not bind it to a public
interface without adding appropriate production security controls.
