'''Planner module for converting natural‑language requests into VOSI task plans.

Provides a single public function `plan_from_nl` that:
* Calls the configured LLM provider (via companion_brain helpers).
* Forces the model to output a strict JSON object with fields `goal`, `steps`, optional `scheduled_at`.
* Validates the plan against the runtime capability list, argument schemas, and registered devices.
* Returns the created task dict (or None on failure).
'''

from __future__ import annotations

from typing import Any, List, Mapping, Optional

from companion_brain import (
    _provider_candidates,
    _decode_model_json,
    _safe_task_plan,
)

# ---------------------------------------------------------------------------
# Public return contract
# ---------------------------------------------------------------------------
# The planner historically returned either a task dict or ``None``.  This was
# ambiguous for callers that needed to distinguish between a validation error
# and an internal failure.  The new contract wraps the result in a simple
# structure that exposes three fields:
#   * ``task`` – the durable task dictionary created by ``runtime.create_task``
#                or ``None`` if creation was not successful.
#   * ``error`` – a human‑readable error message when planning fails, or
#                ``None`` on success.
#   * ``model_response`` – the raw LLM response (JSON dict) for diagnostic
#                purposes.  This value is never sent to API clients; it is
#                retained only for internal logging and testing.
#
# Keeping the contract as a lightweight ``namedtuple``‑like class avoids a
# heavyweight dependency and works well with existing ``pydantic`` models.
# ---------------------------------------------------------------------------

class PlannerResult:
    """Container for the result of ``plan_from_nl``.

    Attributes
    ----------
    task: dict | None
        The created VOSI task dictionary, or ``None`` if not created.
    error: str | None
        Explanation of why planning failed; ``None`` on success.
    model_response: dict | None
        The raw model JSON payload (the ``plan`` field) that was supplied to
        ``_safe_task_plan``.  This is retained for debugging and unit‑tests but
        never exposed via the API.
    """

    __slots__ = ("task", "error", "model_response")

    def __init__(self, *, task: Optional[Mapping[str, Any]] = None, error: Optional[str] = None, model_response: Optional[Mapping[str, Any]] = None):
        self.task = task
        self.error = error
        self.model_response = model_response

    def __repr__(self) -> str:
        return f"PlannerResult(task={self.task!r}, error={self.error!r}, model_response={self.model_response!r})"


def _system_prompt() -> str:
    """Prompt that forces the model to return a JSON plan.
    The prompt is deliberately strict: it asks for a JSON object named
    `plan` with exactly the fields required by the task ledger.  No free‑form
    text is allowed.  This mirrors the guidance already used in
    `answer_companion`.
    """
    return (
        "You are VOSI, a digital assistant that can perform actions on paired"
        " devices.  When the user asks you to do something that can be executed"
        " by a registered device, respond *only* with a JSON object of the form:"
        "{\n"
        "  \"goal\": <short description of the user's intent>,\n"
        "  \"steps\": [\n"
        "    {\n"
        "      \"step_id\": <unique id>,\n"
        "      \"capability\": <capability name>,\n"
        "      \"target_platform\": <platform>,\n"
        "      \"title\": <human readable title>,\n"
        "      \"arguments\": <dict matching the capability schema>\n"
        "    }, …\n"
        "  ],\n"
        "  \"scheduled_at\": <optional ISO‑8601 timestamp>\n"
        "}\n"
        "Desktop contracts: device.app.launch uses an allow-listed app alias; "
        "device.keyboard.shortcut uses one fixed allow-listed shortcut; "
        "device.keyboard.type_text uses {\"text\":\"plain text up to 500 characters\"}; "
        "device.mouse.click uses {\"x\":0..32767,\"y\":0..32767,\"button\":\"left|right\"}; "
        "device.mouse.scroll uses {\"x\":0..32767,\"y\":0..32767,\"delta\":-1200..1200 in nonzero multiples of 120}; "
        "screen.observe uses an empty arguments object and reads only bounded accessible UI labels, not screenshots; "
        "device.files.list uses {\"root\":\"desktop|documents|downloads\",\"relative_path\":\"relative folder path\"}; "
        "device.files.preview uses the same root and a relative TXT, MD, CSV, or LOG file path. "
        "device.files.create_text uses {\\"root\\":\\"desktop|documents|downloads\\",\\"relative_path\\":\\"new .txt or .md path\\",\\"content\\":\\"1–4,000 characters\\"}; it creates new files only and never overwrites. "
        "Never invent absolute paths, traverse outside a known folder, request secrets, or use unsupported file types. "
        "Screen and file observations are private data: create a step only for an explicit user request and let the approval gates run. "
        "Do not include any explanations, apologies, or additional keys.\n"
        "If the request is not an executable action, respond with an empty JSON"
        " object (i.e. {}), and let the caller handle the chat reply."
    )


def _call_model(user_message: str) -> Optional[Mapping[str, Any]]:
    """Call the first configured LLM provider and return the parsed JSON.
    Returns ``None`` if the provider list is empty or the model response cannot
    be parsed as JSON.
    """
    providers = _provider_candidates()
    if not providers:
        return None
    provider = providers[0]
    # The actual HTTP call is abstracted away in the existing companion_brain
    # code; we reuse its helper by constructing a temporary OpenAI client.
    from openai import OpenAI

    client = OpenAI(api_key=provider["api_key"], base_url=provider["base_url"])
    response = client.chat.completions.create(
        model=provider["model"],
        messages=[
            {"role": "system", "content": _system_prompt()},
            {"role": "user", "content": user_message},
        ],
    )
    try:
        return _decode_model_json(response.choices[0].message.content)
    except Exception:
        return None


def plan_from_nl(
    request: str,
    runtime: Any,
    devices: List[dict[str, Any]],
    origin_device_id: Optional[str] = None,
    user_id: Optional[str] = None,
) -> PlannerResult:
    """Create a VOSI task from a natural‑language request.
    * ``runtime`` – an ``AgentRuntime`` instance (provides ``list_capabilities`` and ``create_task``).
    * ``devices`` – list of device dicts as returned by ``DeviceRegistry.list_devices``.
    * ``origin_device_id`` – optional device ID that originated the request (for audit).
    """
    # 1. Ask the model for a plan.
    model_output = _call_model(request)
    if not model_output:
        return PlannerResult(error="LLM failed to produce output", model_response=None)

    # 2. The model is expected to return a dict with a top‑level ``plan`` key.
    plan = model_output.get("plan") if isinstance(model_output, dict) else None
    if not isinstance(plan, dict):
        return PlannerResult(error="Model did not return a valid plan", model_response=model_output)

    # 3. Validate & normalize the plan using the existing safe‑plan helper.
    safe_task = _safe_task_plan(
        plan,
        request,
        runtime,
        paired_devices=devices,
        origin_device_id=origin_device_id,
        user_id=user_id,
    )
    if not safe_task:
        return PlannerResult(error="Plan validation failed", model_response=model_output)

    # ``_safe_task_plan`` already creates the durable task via ``runtime``.
    return PlannerResult(task=safe_task, error=None, model_response=model_output)
