# CHERRY Phase 3.5–3.7 Progress

## Phase 3.5 policy preview
- Authenticated `POST /browser-agent/actions/preview` classifies read-only, navigation, link-click and text-fill actions by risk.
- Cross-host navigation and link clicks/text fill preview as approval-required.
- Unknown and high-impact actions are blocked by policy.
- **This is a preview endpoint, not approval UX or an execution grant.** Browser executor still uses the previous approval-token mechanism; replacement with contextual, one-action approval bound to the action payload remains outstanding.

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
- Phase 3 browser workflow runs existing browser tests plus `tests/test_browser_agent_phase35_36.py`, including explicit research-intent and bounded research pipeline checks.
- Latest run status is checked separately in GitHub Actions.
