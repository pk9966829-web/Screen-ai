"""Account-authenticated, user-controlled personal memory API for CHERRY AI."""
from __future__ import annotations

import hashlib
from typing import Any

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

import identity_api
from identity_store import IdentityError
from companion_brain import (
    _save_memory_candidates,
    delete_companion_memory,
    get_companion_memories,
    get_memory_settings,
    set_memory_enabled,
)

router = APIRouter(prefix="/personal-memory", tags=["CHERRY Personal Memory"])


class MemorySettingsRequest(BaseModel):
    enabled: bool


class MemoryWriteRequest(BaseModel):
    content: str = Field(min_length=3, max_length=300)
    category: str = Field(default="other", max_length=32)


def _account(authorization: str | None) -> dict[str, Any]:
    scheme, separator, token = (authorization or "").partition(" ")
    if not separator or scheme.lower() != "bearer" or not token.strip():
        raise HTTPException(status_code=401, detail="Sign in to manage personal memory.")
    try:
        return identity_api.store.authenticate(token.strip())
    except IdentityError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc)) from exc


def _memory_key(content: str) -> str:
    digest = hashlib.sha256(" ".join(content.split()).casefold().encode("utf-8")).hexdigest()[:24]
    return f"user_note_{digest}"


@router.get("/settings")
def read_memory_settings(authorization: str | None = Header(default=None)):
    account = _account(authorization)
    return {"success": True, "settings": get_memory_settings(account["user_id"])}


@router.put("/settings")
def update_memory_settings(
    request: MemorySettingsRequest,
    authorization: str | None = Header(default=None),
):
    account = _account(authorization)
    return {
        "success": True,
        "settings": set_memory_enabled(account["user_id"], request.enabled),
    }


@router.get("")
def list_personal_memories(
    limit: int = 50,
    authorization: str | None = Header(default=None),
):
    account = _account(authorization)
    safe_limit = max(1, min(int(limit), 50))
    return {
        "success": True,
        "settings": get_memory_settings(account["user_id"]),
        "memories": get_companion_memories(limit=safe_limit, user_id=account["user_id"]),
    }


@router.post("")
def create_personal_memory(
    request: MemoryWriteRequest,
    authorization: str | None = Header(default=None),
):
    account = _account(authorization)
    content = " ".join(request.content.split()).strip()
    saved = _save_memory_candidates(
        [{"key": _memory_key(content), "category": request.category, "content": content}],
        user_id=account["user_id"],
    )
    if saved != 1:
        raise HTTPException(
            status_code=422,
            detail="This memory is invalid or contains information CHERRY AI is not allowed to store.",
        )
    return {"success": True, "memories": get_companion_memories(user_id=account["user_id"])}


@router.put("/{memory_id}")
def update_personal_memory(
    memory_id: int,
    request: MemoryWriteRequest,
    authorization: str | None = Header(default=None),
):
    account = _account(authorization)
    user_id = account["user_id"]
    current = next(
        (item for item in get_companion_memories(user_id=user_id) if item["id"] == memory_id),
        None,
    )
    if current is None:
        raise HTTPException(status_code=404, detail="Memory not found.")
    content = " ".join(request.content.split()).strip()
    saved = _save_memory_candidates(
        [{"key": current["memory_key"], "category": request.category, "content": content}],
        user_id=user_id,
    )
    if saved != 1:
        raise HTTPException(
            status_code=422,
            detail="This memory is invalid or contains information CHERRY AI is not allowed to store.",
        )
    return {"success": True, "memory": next(
        item for item in get_companion_memories(user_id=user_id) if item["memory_key"] == current["memory_key"]
    )}


@router.delete("/{memory_id}")
def remove_personal_memory(
    memory_id: int,
    authorization: str | None = Header(default=None),
):
    account = _account(authorization)
    if not delete_companion_memory(memory_id, user_id=account["user_id"]):
        raise HTTPException(status_code=404, detail="Memory not found.")
    return {"success": True, "deleted": True, "memory_id": memory_id}
