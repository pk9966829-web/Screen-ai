# Phase 10 — Call Intelligence

## Scope

Phase 10 develops CHERRY AI's opt-in receptionist and call-summary workflow while preserving caller consent, Android platform boundaries, and account-scoped access.

### 10.1 Consent and live-call bridge
- Require explicit caller DTMF consent marker before starting AI audio.
- Keep the receptionist feature disabled until server configuration is complete.
- Identify CHERRY AI as an AI assistant; do not impersonate the owner.
- Never record audio; persist text-only transcript if owner-configured history is enabled.

### 10.2 Structured call intelligence
- Extract caller name, purpose, urgency, callback intent, and callback time conservatively.
- Only caller-labeled utterances can trigger caller-intent fields; receptionist prompts are excluded.
- Do not claim a callback was delivered or promised.
- Bound transcript and output field sizes; empty transcripts must be marked for manual review.

### 10.3 Account-protected history and follow-up
- Protect history and detail/status endpoints with owner account identity.
- Keep list responses compact and detail transcripts behind authenticated detail access.
- Provide reviewed/callback-done state transitions and local urgency/callback notifications.
- Allow owner-authenticated deletion of a call record; Android requires an explicit confirmation before deletion.

### 10.4 Android call detection
- Android CallScreeningService is metadata-only, opt-in, and does not answer, reject, silence, or record cellular calls.
- AI live audio is provided by the separate Exotel/PSTN route, with caller consent.

## Validation notes

Backend unit tests cover structured extraction and false-positive suppression. CI builds the backend and Android APK. Real PSTN, carrier-forwarding, Exotel deployment, and physical Android behavior still require environment credentials and device testing.
