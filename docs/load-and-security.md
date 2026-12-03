# Load Hardening and Security Notes

## Secrets and sensitive data

- User passwords are stored as salted PBKDF2 password hashes; plaintext passwords
  are not stored or returned by customer-facing services.
- Authentication tokens are opaque random session tokens held server-side in
  process memory. Never log or expose tokens.
- Administrator worker listings expose only `cnic_masked` (last four digits).
  Full CNIC, phone numbers and password hashes must never be sent to customers.
- Keep Android release signing secrets out of source control. `key.properties`
  must be gitignored; commit only the placeholder `key.properties.example`.
- The optional admin HTTP bridge binds to `127.0.0.1` by default and should not
  be exposed directly to an untrusted network.

## Current connection/load behavior

The TCP backend uses a thread per connection. The listening socket backlog is
128, allowing the operating system to queue a larger burst of incoming
connections while worker threads are being scheduled.

SQLite connections enable foreign-key enforcement, a 15,000 ms busy timeout,
WAL journaling and `synchronous=NORMAL`. WAL allows readers to proceed alongside
a writer and improves practical concurrency for this local application.

## Production scaling boundary

SQLite still has a single-writer limit; WAL does not make writes multi-writer.
For a large production deployment or sustained high write concurrency, migrate
to PostgreSQL and protect client/server traffic with TLS. Do not treat the
development TCP listener, in-memory sessions or demo cleartext configuration
as a complete production security boundary.
