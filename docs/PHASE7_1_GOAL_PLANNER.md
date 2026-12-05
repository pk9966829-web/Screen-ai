# CHERRY AI Phase 7.1 — Task Planner & Goal Understanding

Phase 7.1 establishes a pure, side-effect-free model interpretation contract in backend/goal_planner_contract.py.

Supported intent types:
- actionable: bounded proposed steps.
- informational: no execution steps.
- clarification_required: no steps and a user-facing clarification.

Validation bounds goal text to 1,200 chars, step count to 20, step titles to 240 chars, IDs to 64 chars, capability names to 120 chars, platform names to 40 chars, and clarification text to 500 chars. IDs must be unique and each step must have exactly the contract fields.

**Safety boundary:** This contract only normalizes and validates a proposal. It does not call an LLM, create AgentRuntime tasks, dispatch capabilities, interact with devices, or grant approvals. Runtime capability allowlists, schema validation, owner/device scoping and approval checks remain downstream.

Focused tests: backend/tests/test_phase7_1_goal_planner_contract.py. Run from backend with:
`py -3.12 -m pytest tests/test_phase7_1_goal_planner_contract.py -q`
