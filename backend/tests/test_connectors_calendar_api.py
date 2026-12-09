"""Google Calendar connector endpoint permission and validation tests."""
import pytest
from fastapi import HTTPException

import connectors_calendar_api as calendar


def test_create_event_requires_confirmation(monkeypatch):
    monkeypatch.setattr(calendar, "_account", lambda authorization: {"user_id": "acct-a"})
    monkeypatch.setattr(calendar, "_calendar_service", lambda *args: pytest.fail("service must not be called"))
    req = calendar.CalendarEventRequest(summary="Test", start="2026-12-10T10:00:00+05:30",
        end="2026-12-10T11:00:00+05:30", confirmed=False)
    with pytest.raises(HTTPException) as error:
        calendar.create_event(req, authorization="token")
    assert error.value.status_code == 403


def test_create_event_requires_timezone(monkeypatch):
    monkeypatch.setattr(calendar, "_account", lambda authorization: {"user_id": "acct-a"})
    req = calendar.CalendarEventRequest(summary="Test", start="2026-12-10T10:00:00",
        end="2026-12-10T11:00:00", confirmed=True)
    with pytest.raises(HTTPException) as error:
        calendar.create_event(req, authorization="token")
    assert error.value.status_code == 422


def test_create_event_rejects_end_before_start(monkeypatch):
    monkeypatch.setattr(calendar, "_account", lambda authorization: {"user_id": "acct-a"})
    monkeypatch.setattr(calendar, "_calendar_service", lambda *args: pytest.fail("service must not be called"))
    req = calendar.CalendarEventRequest(summary="Test", start="2026-12-10T11:00:00+05:30",
        end="2026-12-10T10:00:00+05:30", confirmed=True)
    with pytest.raises(HTTPException) as error:
        calendar.create_event(req, authorization="token")
    assert error.value.status_code == 422


def test_event_update_requires_confirmation(monkeypatch):
    monkeypatch.setattr(calendar, "_account", lambda authorization: {"user_id": "acct-a"})
    monkeypatch.setattr(calendar, "_calendar_service", lambda *args: pytest.fail("service must not be called"))
    with pytest.raises(HTTPException) as error:
        calendar.update_event("evt-123", calendar.CalendarUpdateRequest(summary="Updated", confirmed=False), authorization="token")
    assert error.value.status_code == 403
