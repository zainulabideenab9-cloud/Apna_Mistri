# Apna Mistri Admin Dashboard

A small vanilla-JavaScript administrator interface served by a Python standard
library HTTP bridge. There is no frontend build step and no third-party Python
package for the bridge.

## Run locally

1. Open a terminal in the `server/` directory.
2. Initialize and seed the database if this is a new local setup:

   ```bash
   python -c "from app.database.connection import initialize_schema; from app.database.seed_db import seed_database; initialize_schema(); seed_database()"
   ```

   The seed directory is `server/data/seed/`. It should contain
   `job_categories.csv` and `lahore_areas.csv`; `survey_rates.csv` is optional.

3. Provision an administrator account directly in the database. Public
   `auth.register` registration is not allowed to create administrator users.
   Follow the project's password-hash/authentication conventions when
   provisioning credentials; do not store a plaintext password in the database.
4. Start the bridge from `server/`:

   ```bash
   python -m app.http_bridge
   ```

5. Open <http://127.0.0.1:8080/> in your browser. To use another port:

   ```bash
   APNA_MISTRI_BRIDGE_PORT=8090 python -m app.http_bridge
   ```

The bridge creates one shared `Dispatcher` instance. Authentication sessions
therefore remain in the dispatcher's process-local session map while the
bridge process is running.

## Included administrator tools

- Dashboard summary cards.
- Worker verification list and approve/reject actions.
- Complaint list and resolution form.
- Weekly summary report.
- Price-model retraining trigger.
- Recent event-log viewer.

Worker records display `cnic_masked` only. The dashboard does not request or
render full CNIC values, phone numbers or password hashes.

## Security notes

- The bridge binds to `127.0.0.1` by default and is intended for local
  administrator use only. Do not expose it directly to a public network.
- The bridge forwards action and payload to the existing Dispatcher. It does
  not implement a second authorization system; role enforcement remains in
  the Dispatcher and backend services.
- The browser keeps the session token in page memory only. Reloading the page
  requires signing in again; it does not persist tokens to localStorage or
  sessionStorage.
- The bridge rejects request bodies larger than 64 KB and returns JSON errors
  for malformed JSON.
- Use HTTPS, a proper deployment proxy, network access controls and production
  session hardening before any remote deployment.
