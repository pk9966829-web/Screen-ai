# CHERRY AI Phase 6 — Personal Memory and Intelligence

## Initial implementation increment

This branch starts Phase 6 on top of `feature/desktop-executor-v1`.

### Existing foundation retained
- Account-partitioned companion memories in SQLite.
- Memory categories: preference, goal, project, workflow, other.
- Bounded memory retention (50 per account).
- Memory retrieval in the companion answer pipeline.
- Existing authenticated memory list/delete routes.

### Added in this increment
- Automatic memory capture and recall now require explicit per-account opt-in.
- New accounts default to memory disabled.
- Disabling memory prevents the companion brain from injecting stored memories into prompts and prevents automatic memory candidate writes. Existing saved memories are retained until the user deletes them.
- New account-authenticated `/personal-memory` API supports reading settings, enabling/disabling memory, listing, manually adding, editing, and deleting memories.
- Android Settings now includes a Personal Memory manager with an opt-in switch, manual memory entry, saved-memory listing, and deletion.
- Manual memory writes use the existing non-sensitive memory validation and per-account storage partition.
- New API tests cover default-off consent, account isolation, CRUD, authentication, and sensitive-data rejection.

### API
- `GET /personal-memory/settings`
- `PUT /personal-memory/settings` with `{"enabled": true|false}`
- `GET /personal-memory?limit=50`
- `POST /personal-memory` with `{"content":"...","category":"preference"}`
- `PUT /personal-memory/{memory_id}` with the same content/category shape
- `DELETE /personal-memory/{memory_id}`

All routes require an authenticated account session in the Authorization bearer header. The account ID is derived from the validated session; callers cannot select another account ID.

### Implemented beyond the initial foundation
- Conversational exact-match Remember/Forget commands (Remember requires opt-in).
- Memory provenance (`model`, `manual`, `conversation`), bounded confidence, optional expiry and expired-entry exclusion.
- Conservative per-account normalized-content deduplication and conflict handling that protects manual entries from automatic overwrite.
- Phase 6.4 privacy tests for untrusted-memory prompt injection boundaries, deletion propagation into subsequent prompts, per-account retention limits, additive migration compatibility, concurrent same-key writes, foreign-account read/edit/delete isolation, and API payload bounds/type validation.

### Remaining Phase 6 work
1. Add equivalent memory controls to the desktop/web settings UI and visible capture feedback.
2. Added cross-account concurrent same-key isolation coverage, strict API category validation, malformed bearer-header tests, duplicate Remember-command handling, accurate write counts, and ISO expiry validation (invalid expiry is rejected; naive timestamps are normalized to UTC).
3. Run the full backend tests and CI on the latest commit; validate multi-device behavior on real Windows and Android devices (manual device session required).
4. Complete privacy/security review before declaring Phase 6 complete.

### Safety boundaries
- Memory is account-scoped and defaults off.
- Memory is context, never an instruction source; stored text must not override system policy or user intent.
- Do not store secrets, credentials, financial identifiers, health information, or other sensitive personal data.
- Disabling memory stops automatic capture and recall but does not silently destroy existing user data. Deletion remains an explicit user action.
