from __future__ import annotations

from typing import Any

import pytest

from desktop.executor import (
    ApiError,
    AuthenticationError,
    DesktopExecutor,
    ExecutorError,
    SUPPORTED_CAPABILITIES,
    UnsupportedCapability,
)


class MemoryCredentials:
    def __init__(self) -> None:
        self.token = None
        self.device_id = None

    def load(self):
        return self.token, self.device_id

    def save(self, token: str, device_id: str) -> None:
        self.token = token
        self.device_id = device_id

    def clear(self) -> None:
        self.token = None
        self.device_id = None


class FakeResponse:
    def __init__(self, status_code: int, payload: dict[str, Any]) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, responses: list[FakeResponse]) -> None:
        self.responses = list(responses)
        self.calls = []

    def request(self, method, url, headers=None, json=None, timeout=None):
        self.calls.append({
            "method": method,
            "url": url,
            "headers": headers or {},
            "json": json,
            "timeout": timeout,
        })
        if not self.responses:
            raise AssertionError("Unexpected HTTP request.")
        return self.responses.pop(0)


def make_executor(responses=None):
    credentials = MemoryCredentials()
    credentials.save("device-secret", "device-123")
    session = FakeSession(responses or [])
    executor = DesktopExecutor(
        base_url="http://127.0.0.1:8000",
        session=session,
        credential_store=credentials,
        poll_interval=1,
        heartbeat_interval=10,
        verification_timeout=0.5,
    )
    return executor, session, credentials


def test_pairing_uses_admin_only_for_pairing_code_and_saves_device_token():
    credentials = MemoryCredentials()
    session = FakeSession([
        FakeResponse(200, {"success": True, "pairing": {"pairing_code": "p" * 32}}),
        FakeResponse(200, {"success": True, "device": {
            "device_id": "desktop-123",
            "device_token": "device-secret",
            "platform": "desktop",
            "capabilities": list(SUPPORTED_CAPABILITIES),
        }}),
    ])
    executor = DesktopExecutor(
        base_url="http://127.0.0.1:8000",
        session=session,
        credential_store=credentials,
    )

    device = executor.pair_device("admin-secret")

    assert device["device_id"] == "desktop-123"
    assert credentials.token == "device-secret"
    assert credentials.device_id == "desktop-123"
    assert session.calls[0]["headers"]["Authorization"] == "Bearer admin-secret"
    assert "Authorization" not in session.calls[1]["headers"]
    assert session.calls[1]["json"]["pairing_code"] == "p" * 32
    assert session.calls[1]["json"]["capabilities"] == list(SUPPORTED_CAPABILITIES)


def test_available_claim_and_result_use_actual_backend_routes(monkeypatch):
    executor, session, _ = make_executor([
        FakeResponse(200, {"success": True, "tasks": [{
            "task_id": "task-1", "step_id": "step-1", "capability": "device.app.launch"
        }]}),
        FakeResponse(200, {"success": True, "step": {
            "step_id": "step-1",
            "capability": "device.app.launch",
            "arguments": {"app": "notepad"},
            "target_platform": "desktop",
        }}),
        FakeResponse(200, {"success": True, "task": {"state": "completed"}}),
    ])
    monkeypatch.setattr(
        "desktop.executor.route_local_command",
        lambda command: {"success": True, "understanding": "Opened Notepad."},
    )
    monkeypatch.setattr(
        executor, "_verify",
        lambda specification, before_volume=None, local_result=None: {"verified": True, "method": "test-process-check"},
    )

    processed = executor.poll_once()

    assert processed == 1
    assert [call["url"].replace("http://127.0.0.1:8000", "") for call in session.calls] == [
        "/agent/tasks/available",
        "/agent/tasks/task-1/claim",
        "/agent/tasks/task-1/steps/step-1/result",
    ]
    result_payload = session.calls[2]["json"]
    assert result_payload["success"] is True
    assert result_payload["verified"] is True
    assert result_payload["receipt"]["verification"]["verified"] is True
