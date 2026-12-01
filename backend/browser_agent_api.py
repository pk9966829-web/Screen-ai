"""Token-protected, read-only public browsing endpoints for CHERRY Phase 3."""
from __future__ import annotations

import hashlib
import hmac
import os

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field

from browser_agent_core import BrowserAgentError, inspect_public_page, read_public_page, research_public_web, search_public_web, synthesize_research\nfrom browser_agent_actions import start_session, act

router = APIRouter(prefix="/browser-agent", tags=["CHERRY Browser Agent"])


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)


class ReadRequest(BaseModel):
    url: str = Field(min_length=1, max_length=2048)


def _authorize(token: str | None):
    expected = os.getenv("CHERRY_BROWSER_AGENT_TOKEN", "").strip()
    if not expected:
        raise HTTPException(status_code=503, detail="Browser agent API is disabled until CHERRY_BROWSER_AGENT_TOKEN is configured.")
    if not token or not hmac.compare_digest(hashlib.sha256(token.encode()).digest(), hashlib.sha256(expected.encode()).digest()):
        raise HTTPException(status_code=401, detail="Browser agent token is invalid.")


def _run(operation, value):
    try:
        return {"success": True, "data": operation(value)}
    except BrowserAgentError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/search")
def browser_search(request: SearchRequest, x_cherry_browser_token: str | None = Header(default=None)):
    _authorize(x_cherry_browser_token)
    return _run(search_public_web, request.query)


@router.post("/read")
def browser_read(request: ReadRequest, x_cherry_browser_token: str | None = Header(default=None)):
    _authorize(x_cherry_browser_token)
    return _run(read_public_page, request.url)

@router.post("/inspect")
def browser_inspect(request: ReadRequest, x_cherry_browser_token: str | None = Header(default=None)):
    _authorize(x_cherry_browser_token)
    return _run(inspect_public_page, request.url)

class ResearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    max_sources: int = Field(default=4, ge=1, le=4)


@router.post("/research")
def browser_research(request: ResearchRequest, x_cherry_browser_token: str | None = Header(default=None)):
    _authorize(x_cherry_browser_token)
    try:
        return {"success": True, "data": research_public_web(request.query, request.max_sources)}
    except BrowserAgentError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

class ResearchSynthesisRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    max_sources: int = Field(default=4, ge=1, le=4)


@router.post("/research/synthesize")
def browser_research_synthesize(request: ResearchSynthesisRequest, x_cherry_browser_token: str | None = Header(default=None)):
    _authorize(x_cherry_browser_token)
    try:
        evidence = research_public_web(request.query, request.max_sources)
        return {"success": True, "data": synthesize_research(evidence)}
    except BrowserAgentError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


class BrowserActionRequest(BaseModel):
    action: str = Field(min_length=1, max_length=30)
    session_id: str | None = Field(default=None, max_length=100)
    target: str | None = Field(default=None, max_length=2048)
    text: str | None = Field(default=None, max_length=500)
    approval_token: str = Field(min_length=1, max_length=200)


@router.post("/actions/start")
def browser_action_start(request: ReadRequest, x_cherry_browser_token: str | None = Header(default=None),
                         approval_token: str = Header(default="", alias="X-Cherry-Browser-Approval")):
    _authorize(x_cherry_browser_token)
    try:
        return {"success": True, "data": start_session(request.url, approval_token)}
    except BrowserAgentError as exc:
        raise HTTPException(status_code=403 if "approval" in str(exc).lower() else 422, detail=str(exc)) from exc


@router.post("/actions")
def browser_action(request: BrowserActionRequest, x_cherry_browser_token: str | None = Header(default=None),
                   x_cherry_browser_approval: str | None = Header(default=None)):
    _authorize(x_cherry_browser_token)
    try:
        token = x_cherry_browser_approval or request.approval_token
        if request.action != "start" and not request.session_id:
            raise BrowserAgentError("A browser session ID is required for this action.")
        result = act(request.session_id or "", request.action, token, request.target, request.text)
        return {"success": True, "data": result}
    except BrowserAgentError as exc:
        raise HTTPException(status_code=403 if "approval" in str(exc).lower() else 422, detail=str(exc)) from exc
