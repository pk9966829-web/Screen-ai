"""Ephemeral, bounded lifecycle for user-approved screen observations.

No screenshots are stored. Context is retained in process memory only, tied to
an executor task, and expires quickly or is explicitly cleared on task terminal.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import uuid
from typing import Any


class ScreenObservationSessionStore:
    def __init__(self, *, ttl_seconds: int = 30, max_sessions: int = 8) -> None:
        if isinstance(ttl_seconds, bool) or not isinstance(ttl_seconds, int) or not 1 <= ttl_seconds <= 120:
            raise ValueError("ttl_seconds must be an integer from 1 to 120.")
        if isinstance(max_sessions, bool) or not isinstance(max_sessions, int) or not 1 <= max_sessions <= 32:
            raise ValueError("max_sessions must be an integer from 1 to 32.")
        self.ttl_seconds = ttl_seconds
        self.max_sessions = max_sessions
        self._sessions: dict[str, dict[str, Any]] = {}

    @staticmethod
    def _now(now: datetime | None) -> datetime:
        value = now or datetime.now(timezone.utc)
        if value.tzinfo is None:
            raise ValueError("now must be timezone-aware.")
        return value.astimezone(timezone.utc)

    @staticmethod
    def _bounded_observation(context: dict[str, Any]) -> dict[str, Any]:
        observation = context.get("observation")
        if not isinstance(observation, dict):
            raise ValueError("Screen context must contain an observation object.")
        text = observation.get("text")
        text = text[:4000] if isinstance(text, str) else ""
        regions = observation.get("text_regions")
        regions = regions[:30] if isinstance(regions, list) else []
        elements = observation.get("interactive_elements")
        elements = elements[:60] if isinstance(elements, list) else []
        return {
            "schema_version": 1,
            "window_title": str(observation.get("window_title") or "")[:200] or None,
            "application_name": str(observation.get("application_name") or "")[:128] or None,
            "text": text,
            "text_regions": regions,
            "interactive_elements": elements,
            "source_status": dict(observation.get("source_status") or {}),
            "source_captured_at": dict(observation.get("source_captured_at") or {}),
            "freshness": dict(observation.get("freshness") or {}),
            "screenshot_retained": False,
        }

    def begin(self, task_id: str, context: dict[str, Any], *, now: datetime | None = None) -> dict[str, Any]:
        if not isinstance(task_id, str) or not 1 <= len(task_id.strip()) <= 128:
            raise ValueError("A bounded task identifier is required.")
        captured_at = self._now(now)
        safe_observation = self._bounded_observation(context)
        self.clear_task(task_id)
        while len(self._sessions) >= self.max_sessions:
            oldest = min(self._sessions, key=lambda key: self._sessions[key]["created_at"])
            self._sessions.pop(oldest, None)
        session_id = uuid.uuid4().hex
        expires_at = captured_at + timedelta(seconds=self.ttl_seconds)
        self._sessions[session_id] = {
            "task_id": task_id.strip(),
            "created_at": captured_at,
            "expires_at": expires_at,
            "observation": safe_observation,
        }
        return {
            "session_id": session_id,
            "state": "active",
            "created_at": captured_at.isoformat(),
            "expires_at": expires_at.isoformat(),
            "ttl_seconds": self.ttl_seconds,
            "storage": "ephemeral_process_memory",
            "screenshot_retained": False,
        }

    def get(self, session_id: str, *, now: datetime | None = None) -> dict[str, Any] | None:
        current = self._now(now)
        entry = self._sessions.get(session_id)
        if entry is None:
            return None
        if current >= entry["expires_at"]:
            self._sessions.pop(session_id, None)
            return None
        return {
            "session_id": session_id,
            "state": "active",
            "expires_at": entry["expires_at"].isoformat(),
            "observation": dict(entry["observation"]),
            "screenshot_retained": False,
        }

    def clear(self, session_id: str) -> bool:
        return self._sessions.pop(session_id, None) is not None

    def clear_task(self, task_id: str) -> int:
        keys = [key for key, entry in self._sessions.items() if entry["task_id"] == task_id]
        for key in keys:
            self._sessions.pop(key, None)
        return len(keys)

    def prune(self, *, now: datetime | None = None) -> int:
        current = self._now(now)
        expired = [key for key, entry in self._sessions.items() if current >= entry["expires_at"]]
        for key in expired:
            self._sessions.pop(key, None)
        return len(expired)
