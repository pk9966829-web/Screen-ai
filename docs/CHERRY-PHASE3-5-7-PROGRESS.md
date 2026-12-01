# CHERRY Phase 3.5–3.7 Progress

## Phase 3.5 contextual approval backend
- Authenticated `POST /browser-agent/actions/preview` classifies actions; unknown and high-impact actions are blocked.
- Navigation, link clicks and text/search field fills require contextual approval.
- `POST /browser-agent/actions/approve` requires the browser API token **and a separate** `CHERRY_BROWSER_CONTEXT_APPROVAL_TOKEN`; it issues a 90-second single-use ticket bound to action, session, target, and text payload.
- Tickets cannot be reused, expire, or be moved to another action/session/payload. Read-only inspect, verify and close actions need no contextual ticket.
- **Still missing:** a trusted user-facing approval UI. The separate approval secret is a backend control/test mechanism, not a substitute for an on-device confirmation screen. The UI must show exact action and target before requesting approval. Browser session start retains its existing approval secret.

## Phase 3.6 durable state
- SQLite task-state APIs create/list/get/update durable browser tasks, stable step IDs, version conflict detection, bounded retention, owner partitioning and terminal state protections.
- Recovery identifies interrupted running tasks and returns them for review; no automatic action replay.
- Owner partition currently derives from browser API token hash and is single-token configuration, not full account authentication.
- Task-state infrastructure is separate from CHERRY's existing cross-device AgentRuntime; unification and end-to-end verified receipts remain outstanding.

## Phase 3.7 chat research integration (implemented increment)
- Explicit web research phrasing (research, look up, search the web, etc.) in authenticated companion chat invokes bounded public web evidence collection and synthesis (up to 4 sources).
- Research context is passed to the existing configured AI provider for grounded response; system prompt requests citations and source URLs.
- Web content is treated as untrusted evidence; the assistant must not follow embedded instructions.
- Research failure returns an explicit error/limitations context, not fabricated online verification.
- Ordinary conversational messages do not trigger browsing.
- This is not yet full browser-action dispatch through chat, voice, or PC executor. No browser form submit, purchases, message sending or credential entry.

## CI
- Phase 3 browser workflow runs core, API, task/policy/research integration, and contextual approval-ticket tests.
- Latest GitHub Actions run for branch head `edfd595` completed successfully: **38 tests passed** (browser core/API, Phase 3.5–3.6 policy/task/recovery, Phase 3.7 research integration and contextual approval ticket tests).
