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
