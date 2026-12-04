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
