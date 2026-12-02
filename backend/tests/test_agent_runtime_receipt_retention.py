from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest

from agent_runtime import AgentRuntime, AgentRuntimeError


def _complete_sensitive_step(runtime: AgentRuntime, capability: str):
    task = runtime.create_task(
        goal="Test sensitive receipt retention",
        owner_user_id="user-1",
        origin_device_id="phone-1",
        steps=[{
            "step_id": "step-1",
            "title": "Approved sensitive observation",
            "capability": capability,
            "target_platform": "desktop",
            "arguments": {},
        }],
    )
    runtime.approve_step(task["task_id"], "step-1")
    claimed = runtime.claim_next_step(
        task["task_id"], "desktop-1", "desktop", {capability}
    )
    assert claimed is not None
    runtime.record_step_result(
        task["task_id"], "step-1", "desktop-1",
        True, True,
        {"evidence": "private screen or file data"},
    )
    return task["task_id"]


def test_sensitive_screen_and_file_receipts_are_redacted_after_one_hour(tmp_path):
    runtime = AgentRuntime(tmp_path / "agent.sqlite3")
    for capability in ("screen.observe", "device.files.list", "device.files.preview", "device.keyboard.type_text"):
        task_id = _complete_sensitive_step(runtime, capability)
        with runtime._connect() as db:
            db.execute(
                "UPDATE agent_steps SET receipt_expires_at = ? WHERE task_id = ? AND step_id = ?",
                ("2000-01-01T00:00:00+00:00", task_id, "step-1"),
            )

        task = runtime.get_task(task_id)
        receipt = task["steps"][0]["receipt"]
        assert receipt["evidence_redacted"] is True
        assert "private screen or file data" not in repr(receipt)


def test_non_sensitive_execution_receipts_do_not_receive_sensitive_ttl(tmp_path):
    runtime = AgentRuntime(tmp_path / "agent.sqlite3")
    task = runtime.create_task(
        goal="Open Notepad",
        owner_user_id="user-1",
        origin_device_id="phone-1",
        steps=[{
            "step_id": "step-1",
            "title": "Launch Notepad",
            "capability": "device.app.launch",
            "target_platform": "desktop",
            "arguments": {"app": "notepad"},
        }],
    )
    claimed = runtime.claim_next_step(
        task["task_id"], "desktop-1", "desktop", {"device.app.launch"}
    )
    assert claimed is not None
    runtime.record_step_result(
        task["task_id"], "step-1", "desktop-1",
        True, True, {"verification": {"method": "process_presence"}},
    )
    with runtime._connect() as db:
        row = db.execute(
            "SELECT receipt_expires_at FROM agent_steps WHERE task_id = ? AND step_id = ?",
            (task["task_id"], "step-1"),
        ).fetchone()
    assert row["receipt_expires_at"] is None


def test_sensitive_text_arguments_expire_and_are_redacted(tmp_path):
    runtime = AgentRuntime(tmp_path / "agent.sqlite3")
    task = runtime.create_task(
        goal="Create project notes",
        owner_user_id="user-1",
        origin_device_id="phone-1",
        steps=[{
            "step_id": "step-create",
            "title": "Create approved Markdown file",
            "capability": "device.files.create_text",
            "target_platform": "desktop",
            "arguments": {
                "root": "documents",
                "relative_path": "notes.md",
                "content": "Private draft text",
            },
        }],
    )
    assert task["expires_at"] is not None
    expiry = datetime.fromisoformat(task["expires_at"])
    assert expiry <= datetime.now(timezone.utc) + timedelta(hours=1, seconds=2)
    assert task["steps"][0]["arguments"]["content"] == "Private draft text"
    with runtime._connect() as db:
        db.execute(
            "UPDATE agent_tasks SET expires_at = ? WHERE task_id = ?",
            ("2000-01-01T00:00:00+00:00", task["task_id"]),
        )

    expired = runtime.get_task(task["task_id"])
    assert expired["steps"][0]["arguments"] == {"evidence_redacted": True}


def test_sensitive_task_arguments_cannot_be_retained_beyond_one_hour(tmp_path):
    runtime = AgentRuntime(tmp_path / "agent.sqlite3")
    with pytest.raises(AgentRuntimeError, match="expires_at"):
        runtime.create_task(
            goal="Create project notes",
            owner_user_id="user-1",
            origin_device_id="phone-1",
            expires_at=(datetime.now(timezone.utc) + timedelta(hours=2)).isoformat(),
            steps=[{
                "step_id": "step-create",
                "title": "Create Markdown file",
                "capability": "device.files.create_text",
                "target_platform": "desktop",
                "arguments": {
                    "root": "documents",
                    "relative_path": "notes.md",
                    "content": "Private draft text",
                },
            }],
        )
