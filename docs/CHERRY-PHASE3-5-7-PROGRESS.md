# CHERRY Phase 3.5–3.7 Browser Agent Progress

## Implemented foundation (3.5 / 3.6)
- Authenticated `POST /browser-agent/actions/preview`: context-sensitive risk summary for action, target, and current page.
- Low-risk read-only inspect/verify/close previews; navigation preview flags cross-host change; clicks and text entry preview as approval-required.
- Unsafe/unknown actions are denied by the policy preview. Preview is not a grant and does not execute an action.
- SQLite durable browser task store: create/list/get/update, stable step IDs (idempotent replacement), version conflict detection, bounded retention, owner partitioning, terminal state guard.
- Recovery endpoint marks interrupted running tasks as queued with a recovery note. **No steps are automatically replayed**; user/agent must inspect prior receipt before resuming.
- Task owner is derived from authenticated browser API token hash. This is a single-token partition, not a replacement for account auth. Do not use this mode as a multi-account cloud service.

## API additions
- `POST /browser-agent/actions/preview`
- `POST /browser-agent/tasks`
- `GET /browser-agent/tasks`
- `GET /browser-agent/tasks/{task_id}`
- `PATCH /browser-agent/tasks/{task_id}`
- `GET /browser-agent/tasks/recover`

## Remaining work
- Contextual approval must be delivered to a trusted CHERRY desktop/device surface and bind approval to a single action payload. The current preview endpoint is not that UX and must not be treated as user consent.
- Browser action executor must consume contextual approvals instead of the existing shared static approval token.
- Phase 3.7 requires planner/desktop/chat/voice dispatch integration, verified task receipts, and user/account-bound auth. The current task APIs are durable state infrastructure, not full planner execution.
- Phase 2 and Phase 3 remain draft/unmerged. Real-device/browser acceptance tests still needed.
