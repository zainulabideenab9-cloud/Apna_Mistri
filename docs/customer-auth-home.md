# Apna Mistri customer authentication and home (Chunk 8)

## Customer flow

The customer entry point launches `CustomerApp`, which restores an in-memory
session token through `SessionStore` before choosing the first screen.

1. A signed-out customer sees **Sign In**, with a link to **Sign Up**.
2. Sign Up collects name, phone and password, calls `auth.register` with
   `role: customer`, and then signs in using the same credentials.
3. Sign In calls `auth.login`. The response must identify the account role as
   `customer`; worker and administrator accounts are rejected from this flow.
4. A successful login stores `data.token` through `SessionStore`.
5. The home screen greets the customer, loads service categories, and prompts
   the customer to select a service area.
6. The selected area ID and display name are held in `AuthController` state.
   The area chip opens the searchable area picker backed by `areas.list`.
7. Sign Out calls `auth.logout` when a token is present and always clears the
   local session.

The foundation's `InMemorySessionStore` is suitable for development only.
Replace it with platform secure storage before production deployment.

## Validation and role guard

- Name must contain at least one non-whitespace character.
- Phone input has spaces removed and must match `^\+?[0-9]{10,13}$`.
- A leading `+92` is normalized to a leading `0` before submission.
- Password must contain at least 8 characters.
- Registration payload: `name`, `phone`, `password`, and `role: customer`.
- Login payload: `phone` and `password`.
- If `auth.login` returns a role other than `customer`, the controller clears
  the received token and shows: `This account is not a customer account.`
- Backend `ApiException.message` text is displayed in the form.

CNIC is not collected, displayed or used anywhere in the customer UI.

## Home and area selection

The home screen loads `categories.list` and displays active category names
returned by the backend. If the request fails, it shows a retry affordance and
uses the seven known category labels as a local display fallback:

- Electrician
- Plumber
- AC Technician
- Motor Mechanic
- Carpenter
- Painter
- General Technician

The search field is intentionally disabled in this chunk. The area picker
loads active entries from `areas.list`, supports name filtering, and returns
the selected area to the home screen. When no area has been selected, the home
screen prompts the customer to choose one.

## Run against the local backend

From the `android_app/` directory:

```bash
flutter pub get
flutter run -t lib/main_customer.dart
```

The backend's default TCP port is **5050**. The Android emulator reaches the
development host using **10.0.2.2**, so the default connection is
`10.0.2.2:5050`. `AppConfig` allows host and port overrides for a physical
device or another environment.

Run checks with:

```bash
flutter analyze
flutter test
```

## Implementation boundaries

This chunk adds customer authentication, the customer home screen and area
selection. It does not add worker screens, real booking/search navigation,
or a production secure-storage dependency. The API request/response protocol
remains encapsulated by the existing `ApiClient`.
