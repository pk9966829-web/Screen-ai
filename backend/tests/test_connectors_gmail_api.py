"""Contract and permission tests for account-scoped Gmail connector endpoints."""
import pytest
from fastapi import HTTPException

import connectors_gmail_api as gmail


def test_send_requires_confirmation(monkeypatch):
    monkeypatch.setattr(gmail, "_account", lambda authorization: {"user_id": "acct-a"})
    monkeypatch.setattr(gmail, "_gmail_service", lambda *args: pytest.fail("service must not be called"))
    with pytest.raises(HTTPException) as error:
        gmail.send_message(gmail.GmailSendRequest(recipient="person@example.com", body="Hello", confirmed=False), authorization="token")
    assert error.value.status_code == 403


def test_send_validates_recipient(monkeypatch):
    monkeypatch.setattr(gmail, "_account", lambda authorization: {"user_id": "acct-a"})
    monkeypatch.setattr(gmail, "_gmail_service", lambda *args: pytest.fail("service must not be called"))
    with pytest.raises(HTTPException) as error:
        gmail.send_message(gmail.GmailSendRequest(recipient="bad-address", body="Hello", confirmed=True), authorization="token")
    assert error.value.status_code == 422


def test_search_is_account_scoped_and_count_bounded(monkeypatch):
    observed = {}
    class Messages:
        def list(self, **kwargs):
            observed.update(kwargs)
            return type("Call", (), {"execute": lambda self: {"messages": []}})()
    class Users:
        def messages(self):
            return Messages()
    service = type("Service", (), {"users": lambda self: Users()})()
    monkeypatch.setattr(gmail, "_account", lambda authorization: {"user_id": "acct-b"})
    monkeypatch.setattr(gmail, "_gmail_service", lambda user_id, scope: service)
    response = gmail.search_messages(gmail.GmailSearchRequest(query="from:hello@example.com", count=25), authorization="bearer")
    assert response["account_id"] == "acct-b"
    assert observed["userId"] == "me"
    assert observed["maxResults"] == 25
