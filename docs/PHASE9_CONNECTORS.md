# Phase 9 — Connectors and External Services

Canonical roadmap phase: **9**. Work is being delivered in small reviewable slices;
this foundation does not claim the full phase is complete.

## Slice 9.1 — Account-scoped connector catalog (this PR)

- Establish a stable provider catalog for Gmail, Google Calendar, and Google Drive.
- Declare provider capabilities and OAuth scopes explicitly.
- Require an authenticated CHERRY AI account to read catalog/status endpoints.
- Keep connection status account-associated and never return OAuth token material.
- Require explicit confirmation for external write actions as a policy invariant.
- Add regression tests for metadata uniqueness, declared scopes, defensive copies,
  and the absence of credential fields.

## Slice 9.2 — OAuth security and credential storage (in progress)

Implemented foundation on this branch:
- Fernet-encrypted credential payloads in SQLite, keyed by account ID and connector ID.
- Fail-closed configuration via `CHERRY_CONNECTORS_ENCRYPTION_KEY`; never generate a production
  key silently. Protect and back up this key independently of the database.
- Account-filtered safe connection metadata and a disconnect endpoint that removes only
  the authenticated account's credential row.
- OAuth state generated with cryptographic randomness, stored as SHA-256 hashes, bound to
  account and connector, bounded lifetime (60–900 seconds), and consumed once to prevent replay.
- Regression tests for encryption round trip, cross-account isolation, metadata redaction,
  disconnect, missing/invalid key, state binding and replay.

Not yet implemented in this slice: provider OAuth kickoff/callback endpoints, PKCE verifier
handling, Google revocation endpoint call, and real provider credential exchange. Those must
be connected before calling OAuth lifecycle complete.

## Remaining Phase 9 slices

- **9.3 Gmail:** migrate the existing local single-tenant Gmail paths to account-scoped
  connections; read/search with narrow scopes; send only after user confirmation.
- **9.3 Gmail:** migrate the existing local single-tenant Gmail paths to account-scoped
  connections; read/search with narrow scopes; send only after user confirmation.
- **9.4 Calendar:** read events and create/update events with clear confirmation,
  timezone correctness, conflict checks, and idempotency.
- **9.5 Drive/files:** scoped search and metadata read; download only bounded,
  user-authorized files; validate content types and size.
- **9.6 Connector dispatch:** safe natural-language routing and consistent permission
  checks, audit records, task receipts, and user-visible errors.
- **9.7 Validation:** account-isolation, OAuth security, provider contract tests,
  complete backend suite, and frontend/mobile integration checks.

## Validation boundary

The catalog/status foundation is testable without provider credentials. Live OAuth and
real Gmail/Calendar/Drive operations require user-configured Google OAuth credentials
and must be tested in an environment where those secrets are kept private.
