# Apna Mistri worker onboarding (Chunk 9)

## Worker onboarding flow

The worker entry point runs `WorkerApp` and provides separate sign-in and
registration screens.

1. A new worker opens **Naya account banayen**.
2. Registration collects name, phone, password, CNIC, service category, area
   and experience in years.
3. The app sends `auth.register` with `role: worker`.
4. A successful registration enters the **Tasdeeq Jaari Hai** screen. The
   account does not enter the worker dashboard until the backend reports
   `verification_status: Approved`.
5. Existing workers sign in through `auth.login`. The role must be `worker`.
6. The returned verification status routes the worker:
   - `Pending`: Tasdeeq Jaari Hai
   - `Rejected`: Tasdeeq Rad Ho Gayi
   - `Approved`: Worker Home
7. Approved workers can change availability using
   `worker.availability.set` and read the current value using
   `worker.availability.get`.

The Chunk 9 dashboard intentionally has no booking actions. Pending and
rejected accounts cannot reach the approved worker home screen.

## Validation

- Name is required and cannot be blank.
- Phone is stripped of spaces and must match `^\\+?[0-9]{10,13}$`.
- A leading `+92` is normalized to a leading `0`.
- Password must be at least 8 characters.
- CNIC must contain exactly 13 digits (`^[0-9]{13}$`).
- Service category and area are required selections from backend lists.
- Experience input must be an integer from 0 through 60 years. The backend stores this field as text, so the app sends it as `"<years> years"` (for example, `"4 years"`).

The registration payload uses these fields exactly:
`name`, `phone`, `password`, `role`, `cnic`, `service_category_id`,
`area_id`, and `experience`.

## CNIC handling

CNIC is sent only as part of the worker registration request for backend
verification. The app does not display CNIC after registration, does not
include it on the worker home screen, and does not persist it in the session.
If a future screen needs to show a CNIC reference, it must mask every digit
except the final four. Never log or expose the full CNIC in customer-facing
views.

## Roman Urdu screen copy

- Sign in button: **Sign In Karen**
- Registration link: **Naya account banayen**
- Registration button: **Registration Karen**
- CNIC helper: **CNIC sirf tasdeeq ke liye hai**
- Pending heading: **Tasdeeq Jaari Hai**
- Rejected heading: **Tasdeeq Rad Ho Gayi**
- Worker greeting: **Assalam-o-Alaikum**
- Availability control: **Online Hain**
- Availability values: **Available** and **Busy**
- Trust score: **Trust Score X/100**

## Session restoration note

The shared foundation `SessionStore` interface stores only a token. The
worker controller also needs role and verification fields to decide whether
the worker is pending, rejected or approved. Those fields are held in
controller memory after login; a token-only cold-start session cannot safely
infer them. This chunk clears an unidentifiable token-only session and asks
the worker to sign in again rather than inventing a profile/status endpoint.
Replace the in-memory store with secure platform storage and a versioned
worker session record when persistent profile restoration is implemented.

## Run the worker app

From `android_app/`:

```bash
flutter pub get
flutter analyze
flutter test
flutter run -t lib/main_worker.dart
```

The backend default is TCP port **5050**. For the Android emulator, use
**10.0.2.2:5050**. `AppConfig` keeps the same emulator host and port configured
for the customer app.
