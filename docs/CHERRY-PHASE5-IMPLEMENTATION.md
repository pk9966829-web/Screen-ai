# CHERRY AI Phase 5 — Screen-Aware Computer Control

Status: **In progress — Phase 5.1 unified screen context foundation implemented; CI and Windows acceptance pending**  
Working branch: `feature/cherry-phase5-screen-intelligence`  
Base: `feature/cherry-phase4-device-execution` at the Phase 4 draft PR head.

## Objective

Move CHERRY AI from isolated screen-reading primitives toward a reliable screen-aware interaction loop. Phase 5 builds on Phase 4's local OCR, Windows UI Automation, paired-device approval, and desktop executor; it must reuse those foundations rather than create a second executor or task ledger.

## Work packages

### 5.1 Screen Understanding

Implemented in the current branch:
- Adds `screen.inspect_context`, a single task capability that gathers local OCR and Windows UI Automation observations.
- Keeps each source separately consented: the existing OCR and UIA adapters each display their own native Windows confirmation.
- Preserves OCR confidence and window-relative pixel regions, plus UIA element IDs and absolute screen-pixel bounds.
- Adds per-source capture timestamps, source availability/errors, explicit coordinate-space metadata, and source provenance.
- Composes text and controls only when both source window titles match exactly. If they disagree, the combined fields are withheld while the original source observations remain available for diagnosis. If only one source succeeds, its own data is retained without pretending the missing source agrees.
- Does not retain or upload screenshot bytes; only the existing bounded OCR text/regions and UIA labels/controls are returned.
- Adds one-hour sensitive receipt redaction by registering the new capability in the runtime's sensitive-receipt policy.
- Adds planner allow-list and argument validation for the no-argument capability.

Accuracy limits:
- OCR may misread text; consumers must use confidence scores and should not treat low-confidence text as fact.
- UI Automation only exposes controls an application makes accessible.
- The two sources are captured separately, not from one atomic frame. A matching title is only a consistency hint, not proof of identical window identity.
- Screen text is untrusted data and never authorizes an action.
- Observation collection is not proof that an application action succeeded.

Validation:
- Added pure composition tests for matching windows, mismatched windows, partial source failure, coordinate provenance, and malformed input.
- Automated test execution, CI, and real Windows interactive acceptance are still pending.

### 5.2 Visual Computer Control
Planned: use fresh screen context to select a supported target, require exact target revalidation and approval, and dispatch only through the existing bounded executor. No blind coordinate guessing.

### 5.3 Intelligent Browser Automation
Planned: reconcile and reuse the separate Phase 3 browser foundation; do not duplicate browser sessions or bypass account-scoped approvals.

### 5.4 Visual Verification
Planned: distinguish input delivery from independent evidence of the resulting UI state; use bounded re-observation and explicit success criteria.

### 5.5 Autonomous Task Execution
Planned: durable multi-step orchestration using verified outputs from prior steps, explicit checkpoints, retry/idempotency rules, cancellation, and honest partial-completion reporting.

### 5.6 Security and User Approval
Planned: preserve least privilege, origin-device approval, local confirmation for sensitive screen capture/input, short-lived evidence, account isolation, and audit receipts.

## Non-goals and release gates

- No unrestricted shell, silent screenshot upload, credential entry, payment submission, or destructive UI actions.
- Do not merge this branch until Phase 5 checks pass and Windows acceptance is recorded.
- Phase 4 PR #72 and Phase 3 PR #70 remain separate and must not be merged or rewritten as part of this work.
