import sqlite3

import pytest
from fastapi import HTTPException

import database
import pairing_api


def test_sqlite_connection_uses_bounded_busy_timeout(tmp_path, monkeypatch):
    monkeypatch.setattr(database, "DATABASE_PATH", tmp_path / "busy-timeout.sqlite3")
    connection = database.get_connection()
    try:
        assert connection.execute("PRAGMA busy_timeout").fetchone()[0] == 10_000
    finally:
        connection.close()


def test_smtp_timeout_is_bounded_and_failure_message_does_not_leak_credentials(monkeypatch):
    monkeypatch.setenv("VOSI_SMTP_HOST", "smtp.example.invalid")
    monkeypatch.setenv("VOSI_SMTP_PORT", "587")
    monkeypatch.setenv("VOSI_SMTP_USERNAME", "mail-user")
    monkeypatch.setenv("VOSI_SMTP_PASSWORD", "mail-secret-value")
    monkeypatch.setenv("VOSI_SMTP_FROM", "no-reply@example.invalid")
    calls = []

    def fail_smtp(host, port, timeout):
        calls.append((host, port, timeout))
        raise TimeoutError("mail-secret-value")

    monkeypatch.setattr(pairing_api.smtplib, "SMTP", fail_smtp)
    with pytest.raises(HTTPException) as error:
        pairing_api._send_approval_email(
            "owner@example.invalid",
            "Android phone",
            "https://api.example.invalid/approve",
        )

    assert calls == [("smtp.example.invalid", 587, 15)]
    assert error.value.status_code == 502
    assert "mail-secret-value" not in error.value.detail
