"""Phase 7.4 durable task-state, progress, and audit-ledger tests."""
import sqlite3

import pytest

from agent_runtime import AgentRuntime, AgentRuntimeError


def _step(step_id="volume", capability="device.volume.set", platform="android"):
    arguments = {"volume": 55} if capability == "device.volume.set" else {"app": "calculator"}
    return {
        "step_id": step_id,
        "capability": capability,
        "target_platform": platform,
        "title": f"Run {step_id}",
        "arguments": arguments,
        "depends_on": [],
        "expected_outcome": f"{step_id} action is accepted",
    }


def _runtime(tmp_path):
    return AgentRuntime(tmp_path / "phase7_4.db")


def _append_events(runtime, task_id, count):
    with runtime._connect() as db:
        db.execute("BEGIN IMMEDIATE")
        for index in range(count):
            runtime._record_audit_event(
                db, task_id, "test_progress_marker",
                metadata={"state": "recorded", "attempt": index + 1},
            )
        db.commit()


def test_audit_ledger_is_hash_chained_and_never_truncated(tmp_path):
    runtime = _runtime(tmp_path)
    task = runtime.create_task("Keep a durable task history", [_step()])
    _append_events(runtime, task["task_id"], 125)

    integrity = runtime.verify_audit_chain(task["task_id"])
    assert integrity == {
        "valid": True,
        "event_count": 127,
        "invalid_event_id": None,
    }

    first = runtime.list_audit_events(task["task_id"], limit=40)
    second = runtime.list_audit_events(
        task["task_id"], limit=40,
        before_event_id=first["next_before_event_id"],
    )
    assert first["total"] == 127
    assert first["has_more"] is True
    assert len(first["events"]) == 40
    assert len(second["events"]) == 40
    assert first["events"][-1]["event_id"] < second["events"][0]["event_id"]
    assert len({e["event_id"] for e in first["events"] + second["events"]}) == 80

    with runtime._connect() as db:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute(
                "UPDATE agent_audit_events SET event_type = 'tampered' WHERE task_id = ?",
                (task["task_id"],),
            )
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            db.execute(
                "DELETE FROM agent_audit_events WHERE task_id = ?",
                (task["task_id"],),
            )


def test_legacy_audit_rows_are_backfilled_during_migration(tmp_path):
    database = tmp_path / "legacy_audit.db"
    runtime = AgentRuntime(database)
    task = runtime.create_task("Migrate legacy audit rows", [_step()])
    with runtime._connect() as db:
        db.execute("DROP TRIGGER IF EXISTS agent_audit_events_no_update")
        db.execute("DROP TRIGGER IF EXISTS agent_audit_events_no_delete")
        db.execute(
            "UPDATE agent_audit_events SET prev_hash = '', event_hash = '' WHERE task_id = ?",
            (task["task_id"],),
        )

    migrated = AgentRuntime(database)
    assert migrated.verify_audit_chain(task["task_id"])["valid"] is True
    with migrated._connect() as db:
        triggers = {
            row["name"] for row in db.execute(
                "SELECT name FROM sqlite_master WHERE type = 'trigger'"
            ).fetchall()
        }
    assert "agent_audit_events_no_update" in triggers
    assert "agent_audit_events_no_delete" in triggers


def test_task_progress_exposes_counts_for_every_step_state(tmp_path):
    runtime = _runtime(tmp_path)
    task = runtime.create_task(
        "Track approval and pending work",
        [
            _step("volume"),
            {
                "step_id": "launch",
                "capability": "device.ui.click_element",
                "target_platform": "desktop",
                "title": "Click approved element",
                "arguments": {"element_id": "x" * 20},
                "depends_on": [],
                "expected_outcome": "The control is activated",
            },
        ],
    )
    progress = task["progress"]
    assert progress["total"] == 2
    assert progress["percent"] == 0
    assert progress["settled"] == 0
    assert progress["remaining"] == 2
    assert progress["state_counts"] == {
        "pending": 1,
        "awaiting_approval": 1,
        "running": 0,
        "completed": 0,
        "failed": 0,
        "skipped": 0,
    }


def test_task_snapshot_bounds_embedded_audit_events_but_reports_cursor(tmp_path):
    runtime = _runtime(tmp_path)
    task = runtime.create_task("Bound the task snapshot", [_step()])
    _append_events(runtime, task["task_id"], 125)

    snapshot = runtime.get_task(task["task_id"])
    assert len(snapshot["audit_events"]) == 100
    assert snapshot["audit_event_count"] == 127
    assert snapshot["audit_events_has_more"] is True
    assert snapshot["audit_events_next_before_id"] == snapshot["audit_events"][0]["event_id"]
    assert snapshot["audit_events"][-1]["event_hash"]


def test_audit_event_pagination_respects_task_owner_scope(tmp_path):
    runtime = _runtime(tmp_path)
    task = runtime.create_task(
        "Private audit history", [_step()], owner_user_id="account-a"
    )
    with pytest.raises(AgentRuntimeError, match="Task not found"):
        runtime.list_audit_events(task["task_id"], user_id="account-b")
    assert runtime.list_audit_events(
        task["task_id"], user_id="account-a"
    )["total"] == 2


def test_audit_chain_detects_legacy_row_mutation_after_migration(tmp_path):
    runtime = _runtime(tmp_path)
    task = runtime.create_task("Detect tampering", [_step()])
    with runtime._connect() as db:
        row = db.execute(
            "SELECT event_id FROM agent_audit_events WHERE task_id = ? ORDER BY event_id LIMIT 1",
            (task["task_id"],),
        ).fetchone()
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "UPDATE agent_audit_events SET metadata_json = '{}' WHERE event_id = ?",
                (row["event_id"],),
            )
    assert runtime.verify_audit_chain(task["task_id"])["valid"] is True
