"""Account-scoped external connector catalog and capability declarations.

This module intentionally exposes metadata only. OAuth token exchange and provider
operations are implemented by later Phase 9 slices; no credentials are returned
from these endpoints.
"""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Header

from identity_api import _account

router = APIRouter(prefix="/connectors", tags=["External Connectors"])

_CONNECTORS: tuple[dict[str, Any], ...] = (
    {
        "id": "google_gmail",
        "name": "Gmail",
        "provider": "google",
        "category": "email",
        "status": "available",
        "capabilities": ["email.search", "email.read_metadata", "email.send"],
        "consent_scopes": [
            "https://www.googleapis.com/auth/gmail.readonly",
            "https://www.googleapis.com/auth/gmail.send",
        ],
        "requires_explicit_action_confirmation": True,
    },
    {
        "id": "google_calendar",
        "name": "Google Calendar",
        "provider": "google",
        "category": "calendar",
        "status": "planned",
        "capabilities": ["calendar.read", "calendar.create", "calendar.update"],
        "consent_scopes": [
            "https://www.googleapis.com/auth/calendar.events",
        ],
        "requires_explicit_action_confirmation": True,
    },
    {
        "id": "google_drive",
        "name": "Google Drive",
        "provider": "google",
        "category": "files",
        "status": "planned",
        "capabilities": ["files.search", "files.read_metadata"],
        "consent_scopes": [
            "https://www.googleapis.com/auth/drive.metadata.readonly",
        ],
        "requires_explicit_action_confirmation": True,
    },
)


def connector_catalog() -> list[dict[str, Any]]:
    """Return defensive copies of public connector metadata."""
    return [dict(item, capabilities=list(item["capabilities"]),
                 consent_scopes=list(item["consent_scopes"]))
            for item in _CONNECTORS]


@router.get("/catalog")
def get_connector_catalog(authorization: str | None = Header(default=None)):
    account = _account(authorization)
    return {
        "success": True,
        "account_id": account["user_id"],
        "connectors": connector_catalog(),
    }


@router.get("/status")
def get_connector_status(authorization: str | None = Header(default=None)):
    """Return account-safe connection status; never expose token material."""
    account = _account(authorization)
    return {
        "success": True,
        "account_id": account["user_id"],
        "connections": [
            {"connector_id": item["id"], "status": "not_connected"}
            for item in connector_catalog()
        ],
    }
