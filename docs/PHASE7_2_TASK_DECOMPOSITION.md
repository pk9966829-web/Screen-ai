# CHERRY AI Phase 7.2 — Multi-Step Task Decomposition

## Purpose
Convert the validated Phase 7.1 actionable goal proposal into a bounded,
dependency-aware sequence of explicit atomic steps.

## Contract
- Only actionable plans are accepted.
- A decomposition has 1–10 steps with exact field shapes.
- Each step includes a bounded title/capability/platform, object arguments,
  a concise expected outcome, and explicit predecessor IDs.
- Dependencies must be unique and refer to earlier steps. This establishes a
  stable topological sequence and rejects cycles, self-dependencies, and
  forward/unknown references.
- Independent steps may have an empty dependency list.
- Unsupported fields and excessive step/dependency counts are rejected.

## Safety boundary
This is a pure validation/normalization layer. It does not dispatch, enqueue,
grant capabilities, interpret dependencies as approval, or bypass runtime
allowlists, device/account scope, or approval controls. Runtime validation
remains authoritative before execution.

## Tests
Run from backend:
`py -3.12 -m pytest tests/test_phase7_2_task_decomposition.py -q`
