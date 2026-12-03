# Apna Mistri Flutter foundation (Chunk 7)

## Architecture

`android_app/` is the shared Flutter/Dart codebase for the Android customer and
worker experiences. It has separate entry points while sharing configuration,
networking, session, theme and widget code:

- `lib/main_customer.dart` launches `CustomerApp`.
- `lib/main_worker.dart` launches `WorkerApp`.
- `lib/core/config/` contains backend host, port and timeout configuration.
- `lib/core/network/` implements the NDJSON codec, TCP socket and typed API facade.
- `lib/core/session/` defines a session-store interface and in-memory foundation.
- `lib/shared/` contains the common teal/green, deep-navy and warm off-white theme.

The foundation deliberately has no state-management package and no real
authentication screens. Customer and worker home screens are placeholders for
subsequent feature chunks.

## Run the entry points

From the `android_app/` directory:

```bash
flutter pub get
flutter run -t lib/main_customer.dart
```

For the worker application:

```bash
flutter run -t lib/main_worker.dart
```

Run static analysis and tests with:

```bash
flutter analyze
flutter test
```

## Backend connection

`AppConfig` accepts a configurable host and port. The development defaults are
`10.0.2.2:8765`, which address the host machine from the standard Android
emulator. Change the host for a physical device or another deployment
environment. The port is configurable and must match the TCP server listener.

## NDJSON protocol (actual backend contract)

The backend is a Python threaded TCP server. Each request and response is one
JSON object per line, terminated by a real newline byte (`\n` in Dart source).
TCP reads may split a line across multiple chunks, so the client buffers bytes
until the newline delimiter is received.

A request has this exact envelope:

```json
{
  "request_id": "flutter-1",
  "action": "system.ping",
  "payload": {
    "example_parameter": "value",
    "token": "optional-session-token"
  }
}
```

The `token` member is included inside `payload` only for authenticated actions.
Unauthenticated requests omit it. The `request_id` is a string used to match
the corresponding response.

Success response:

```json
{
  "request_id": "flutter-1",
  "success": true,
  "data": {},
  "error": null
}
```

Error response:

```json
{
  "request_id": "flutter-1",
  "success": false,
  "data": null,
  "error": {
    "code": "INVALID_AREA",
    "message": "Area is invalid.",
    "status": 404
  }
}
```

`ApiClient` checks `success == true`. For unsuccessful responses it throws an
`ApiException` populated from `error.code`, `error.message` and `error.status`.
A successful `auth.login` response includes the session `token` in `data`, and
the API client stores that token for subsequent authenticated calls.

Server-pushed events use a different envelope. The `event` member is a string
event name, and the event payload is in `data`:

```json
{
  "type": "event",
  "event": "availability.changed",
  "data": {
    "worker_user_id": 42,
    "availability": "Busy"
  }
}
```

`MessageCodec.decodeEvent` returns the complete event envelope.
`TcpClient` publishes event envelopes on its broadcast stream and correlates
only non-event responses by `request_id`; event messages never complete a
pending request.

## Supported action surface

The typed API facade uses only the supplied backend actions:

- `system.ping`
- `auth.register`, `auth.login`, `auth.logout`
- `areas.list`, `categories.list`
- `customer.workers.search`, `customer.pricing.estimate`
- `customer.bookings.create`, `customer.bookings.list`,
  `customer.bookings.get`, `customer.bookings.cancel`
- `customer.ratings.create`, `customer.complaints.create`,
  `customer.complaints.list`
- `worker.bookings.list`, `worker.bookings.accept`,
  `worker.bookings.decline`, `worker.bookings.start`,
  `worker.bookings.complete`
- `worker.availability.set`, `worker.availability.get`
- `worker.subscriptions.list`, `worker.subscriptions.active`

No admin actions or additional backend actions are assumed.

## Session storage and next steps

`InMemorySessionStore` is intentionally volatile and loses its token when the
process exits. Replace it with platform-backed secure storage before production
release; the `SessionStore` interface is the swap-in point. The API facade
currently accepts and manages a session token directly so the next application
layer can load and persist it through the chosen store.

Next chunks can add authentication screens, navigation, real customer and
worker workflows, API-to-session orchestration, error/loading states, and
device-specific secure token storage.
