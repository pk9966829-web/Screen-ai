from __future__ import annotations

import pytest

from agent_runtime import AgentRuntime, AgentRuntimeError


def test_screen_action_then_visual_verification_is_sequential_and_failure_stops_task(tmp_path):
    runtime = AgentRuntime(tmp_path / "phase5-sequence.db")
    task = runtime.create_task(
        goal="Click Save and verify the visible saved status",
        origin_device_id="phone-origin",
        owner_user_id="account-a",
        steps=[
            {
                "step_id": "click-save",
                "capability": "device.ui.click_named_element",
                "target_platform": "desktop",
                "title": "Click Save",
                "arguments": {"name": "Save", "control_type": "Button"},
            },
            {
                "step_id": "verify-saved",
                "capability": "screen.verify_text",
                "target_platform": "desktop",
                "title": "Verify saved status",
                "arguments": {
                    "expected_text": "Saved successfully",
                    "minimum_confidence": 80,
                    "expected_application_name": "notepad.exe",
                },
            },
        ],
    )

    with pytest.raises(AgentRuntimeError, match="earlier task steps"):
        runtime.approve_step(task["task_id"], "verify-saved")

    runtime.approve_step(task["task_id"], "click-save")
    first = runtime.claim_next_step(
        task["task_id"], "desktop-1", "desktop",
        {"device.ui.click_named_element", "screen.verify_text"},
    )
    assert first["step_id"] == "click-save"
    runtime.record_step_result(
        task["task_id"], "click-save", "desktop-1",
        True, True,
        {"verification": {
            "verified": True,
            "method": "windows_uia_exact_unique_label_click",
            "detail": "Input delivery acknowledged; app outcome not yet verified.",
        }},
    )

    runtime.approve_step(task["task_id"], "verify-saved")
    second = runtime.claim_next_step(
        task["task_id"], "desktop-1", "desktop",
        {"device.ui.click_named_element", "screen.verify_text"},
    )
    assert second["step_id"] == "verify-saved"
    runtime.record_step_result(
        task["task_id"], "verify-saved", "desktop-1",
        False, False,
        {"verification": {
            "verified": False,
            "method": "foreground_app_and_ocr_exact_token_phrase",
            "detail": "The expected phrase was not found.",
        }},
        error="The expected phrase was not found.",
    )

    final = runtime.get_task(task["task_id"])
    assert final["state"] == "failed"
    assert final["error"] == "The expected phrase was not found."
    assert final["next_step"] is None
    assert final["progress"]["completed"] == 1
