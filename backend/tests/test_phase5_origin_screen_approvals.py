from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

import agent_api
from agent_runtime import AgentRuntime


def _client():
    app = FastAPI()
    app.include_router(agent_api.router)
    return TestClient(app)


def test_phase5_origin_approval_list_approve_and_reject_new_screen_capabilities(tmp_path, monkeypatch):
    agent_api.runtime = AgentRuntime(tmp_path / "phase5-origin-approval.db")
    monkeypatch.setattr(agent_api, "_authorize_device", lambda _authorization: {
        "device_id": "phone-origin",
        "user_id": "account-a",
        "platform": "android",
        "capabilities": ["agent.task.request"],
    })
    cases = [
        ("screen.inspect_context", {}),
        ("screen.verify_text", {"expected_text": "Saved successfully"}),
        ("screen.verify_control", {"expected_name": "Save", "control_type": "Button"}),
        ("device.ui.click_named_element", {"name": "Save", "control_type": "Button"}),
    ]
    tasks = {}
    for index, (capability, arguments) in enumerate(cases):
        task = agent_api.runtime.create_task(
            goal="Review a Phase 5 screen action",
            origin_device_id="phone-origin",
            owner_user_id="account-a",
            steps=[{
                "step_id": f"phase5-{index}",
                "capability": capability,
                "target_platform": "desktop",
                "title": f"Review {capability}",
                "arguments": arguments,
            }],
        )
        tasks[capability] = task

    listed = _client().get(
        "/agent/tasks/pending-approvals",
        headers={"Authorization": "Bearer phone-origin"},
    )
    assert listed.status_code == 200
    approvals = listed.json()["approvals"]
    assert {item["capability"] for item in approvals} == {item[0] for item in cases}
    assert all(len(item["confirmation_digest"]) == 64 for item in approvals)

    approval = next(item for item in approvals if item["capability"] == "screen.verify_control")
    approved = _client().post(
        f"/agent/tasks/{approval['task_id']}/steps/{approval['step_id']}/approve-origin",
        headers={"Authorization": "Bearer phone-origin"},
        json={"confirmation_digest": approval["confirmation_digest"]},
    )
    assert approved.status_code == 200
    assert approved.json()["task"]["steps"][0]["state"] == "ready"

    for item in approvals:
        if item["capability"] == "screen.verify_control":
            continue
        rejected = _client().post(
            f"/agent/tasks/{item['task_id']}/steps/{item['step_id']}/reject-origin",
            headers={"Authorization": "Bearer phone-origin"},
        )
        assert rejected.status_code == 200
        assert rejected.json()["task"]["state"] == "cancelled"
