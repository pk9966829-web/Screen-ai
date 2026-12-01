# CHERRY AI Phase 3.1 — Read-only Browser Foundation

This increment adds a token-protected browser API and isolated Playwright sessions for public web search and page reading. It is read-only: no login/session import, form submission, clicking, uploads, downloads, purchases, messaging, or account changes.

## API
- `POST /browser-agent/search` with `{"query":"..." }`
- `POST /browser-agent/read` with `{"url":"https://public-site.example"}`\n- `POST /browser-agent/inspect` with the same URL; returns bounded headings, button labels, form field metadata (never field values), and form metadata without interacting
- Both require `X-Cherry-Browser-Token`; configure `CHERRY_BROWSER_AGENT_TOKEN`. If unset, endpoints remain disabled (503).
- Search uses a fixed DuckDuckGo HTML route and returns up to 10 parsed search results.
- Read returns title, bounded visible text, and a capped list of public links.

## Safeguards
- HTTPS only; reject URL credentials and local/private/non-global destinations (DNS resolution checked).
- Request interception validates every request; destinations resolving to non-public IPs are blocked.
- New ephemeral context per operation; no saved cookies or storage.
- Fixed timeouts and bounded query, URL, text, and link sizes.
- Page text and links are untrusted data. No action instructions are executed.
- Human challenge, network error, or timeout is a failure, not bypassed.

## Install and local smoke test
Install `backend/browser-agent-requirements.txt`, install Chromium via Playwright, set a long random `CHERRY_BROWSER_AGENT_TOKEN`, then call the endpoints from a local API client. This slice is read-only. Structured page inspection is included; multi-step browser workflows and user-profile sessions are not included yet.
