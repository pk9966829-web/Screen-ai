# CHERRY AI Phase 3 — Browser and Research Foundation

Read-only public browsing and bounded research APIs are implemented as the first Phase 3 increments.

## API
- `POST /browser-agent/search`: public web search, up to 10 results.
- `POST /browser-agent/read`: page title, bounded visible text, and safe links.
- `POST /browser-agent/inspect`: headings, button labels, field metadata (not field values), and form metadata without interaction.
- `POST /browser-agent/research`: gathers evidence from up to 4 unique public hosts, with source URLs and per-source failures.
- All routes require the `X-Cherry-Browser-Token` header. Configure `CHERRY_BROWSER_AGENT_TOKEN`; absent configuration disables the API (503).

## Research endpoint
Request example:
```json
{"query":"topic to research","max_sources":4}
```
The endpoint searches, deduplicates domains, reads public pages, and returns bounded evidence excerpts. It does not yet synthesize conclusions or claim sources prove a point; downstream AI synthesis must treat source text as untrusted data.

## Safeguards
- HTTPS only; URL credentials blocked; local/private/non-global destinations rejected.
- Request interception validates destination URLs.
- Ephemeral browser context for each operation; no cookies or personal profile.
- Bounded timeouts, query lengths, page text, links, sources, and excerpts.
- Website instructions are untrusted. No interaction, login, form submission, downloads, uploads, messaging, purchases, or account changes.
- Challenges/timeouts are failures and are not bypassed.

## Next
Phase 3.3 evidence gathering is underway. Next increments will add structured synthesis with source citations and then controlled browser interaction, approvals, recovery, and integration. Phase 2 real-device acceptance remains pending.

## Phase 3.3 — AI synthesis

- `POST /browser-agent/research/synthesize` gathers up to 4 source excerpts and synthesizes a grounded report using the existing configured OpenAI-compatible CHERRY provider chain.
- Findings and conflicts carry validated source IDs (`S1`–`S4); source URLs are included.
- If providers are unavailable, returns `evidence_only` structured fallback without claiming AI conclusions. Empty evidence returns `no_sources`.
- Evidence is sent as untrusted data. The synthesis prompt ignores instructions embedded in pages and must cite source IDs. Invalid citation IDs are discarded.

## Phase 3.4 — Controlled browser actions (early increment)

- `POST /browser-agent/actions/start` opens an isolated public HTTPS session and returns a session ID, title and bounded visible text.
- `POST /browser-agent/actions` supports `navigate`, exact-link `click_text`, labeled `fill_field` (ordinary text/search fields only), read-only `inspect`, `verify_text`, and `close`.
- Action approvals are sent only through the `X-Cherry-Browser-Approval` header; no approval secret is accepted in the JSON body.
- Both the API token and a separate per-action approval token are required. Configure `CHERRY_BROWSER_ACTION_APPROVAL_TOKEN` separately from `CHERRY_BROWSER_AGENT_TOKEN`.
- Action approval is required for each action call. Sessions expire after 10 minutes and are capped at 5. No personal cookies/profile are loaded.
- Password/hidden/file/submit/button fields are blocked from fill. Form submission, checkout, messaging, uploads, downloads, account changes and secret entry are not supported. Navigation remains public HTTPS-only and request interception blocks unsafe destinations.
- This is an early action foundation, not unattended browsing. The action approval token is a backend configuration gate; later integration must present user-visible, contextual approvals instead of exposing it to an untrusted client.

## Parallel development

Phase 3.3 synthesis and 3.4 action foundation are developed in parallel against the same secure browser engine. Next increments will strengthen action target validation, approval UX, verification/recovery and planner/chat integration.
