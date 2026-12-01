import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import browser_agent_api as api


def test_browser_api_disabled_without_config(monkeypatch):
    monkeypatch.delenv("CHERRY_BROWSER_AGENT_TOKEN", raising=False)
    try:
        api.browser_search(api.SearchRequest(query="hello"), None)
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 503
    else:
        raise AssertionError("API should be disabled without configured token")


def test_browser_api_requires_correct_token(monkeypatch):
    monkeypatch.setenv("CHERRY_BROWSER_AGENT_TOKEN", "test-token")
    try:
        api.browser_search(api.SearchRequest(query="hello"), "wrong")
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 401
    else:
        raise AssertionError("Invalid token accepted")


def test_browser_search_requires_auth_then_calls_core(monkeypatch):
    monkeypatch.setenv("CHERRY_BROWSER_AGENT_TOKEN", "test-token")
    monkeypatch.setattr(api, "search_public_web", lambda q: {"query": q, "results": []})
    result = api.browser_search(api.SearchRequest(query="hello"), "test-token")
    assert result == {"success": True, "data": {"query": "hello", "results": []}}

def test_browser_inspect_auth_and_response(monkeypatch):
    monkeypatch.setenv("CHERRY_BROWSER_AGENT_TOKEN", "test-token")
    monkeypatch.setattr(api, "inspect_public_page", lambda url: {"title": "Example", "headings": []})
    result = api.browser_inspect(api.ReadRequest(url="https://example.com"), "test-token")
    assert result["success"]
    assert result["data"]["title"] == "Example"

def test_browser_research_token_and_response(monkeypatch):
    monkeypatch.setenv("CHERRY_BROWSER_AGENT_TOKEN", "test-token")
    monkeypatch.setattr(api, "research_public_web", lambda query, max_sources: {
        "query": query, "source_count": 1, "sources": [{"title": "Example"}]
    })
    result = api.browser_research(api.ResearchRequest(query="topic", max_sources=2), "test-token")
    assert result["success"]
    assert result["data"]["source_count"] == 1


def test_browser_research_rejects_bad_token(monkeypatch):
    monkeypatch.setenv("CHERRY_BROWSER_AGENT_TOKEN", "test-token")
    try:
        api.browser_research(api.ResearchRequest(query="topic"), "nope")
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 401
    else:
        raise AssertionError("Invalid token accepted")

def test_browser_action_start_requires_api_token(monkeypatch):
    monkeypatch.setenv("CHERRY_BROWSER_AGENT_TOKEN","api-token")
    try:
        api.browser_action_start(api.ReadRequest(url="https://example.com"), "wrong", "approval")
    except Exception as exc:
        assert getattr(exc,"status_code",None)==401
    else:
        raise AssertionError("Browser action start should require API token")

def test_browser_action_requires_api_token(monkeypatch):
    monkeypatch.setenv("CHERRY_BROWSER_AGENT_TOKEN","api-token")
    try:
        api.browser_action(api.BrowserActionRequest(action="close",session_id="x",approval_token="approval"),"wrong","approval")
    except Exception as exc:
        assert getattr(exc,"status_code",None)==401
    else:
        raise AssertionError("Browser action endpoint should require API token")

def test_research_synthesis_endpoint(monkeypatch):
    monkeypatch.setenv("CHERRY_BROWSER_AGENT_TOKEN","api-token")
    monkeypatch.setattr(api,"research_public_web",lambda q,n:{"query":q,"sources":[{"title":"S","url":"https://example.org","evidence":"text"}]})
    monkeypatch.setattr(api,"synthesize_research",lambda evidence:{"query":evidence["query"],"synthesis_status":"evidence_only"})
    result=api.browser_research_synthesize(api.ResearchSynthesisRequest(query="research"),"api-token")
    assert result["data"]["synthesis_status"]=="evidence_only"

def test_action_session_start_uses_approval_token(monkeypatch):
    monkeypatch.setenv("CHERRY_BROWSER_AGENT_TOKEN","api-token")
    monkeypatch.setattr(api,"start_session",lambda url,token:{"session_id":"sid","approved_token":token})
    result=api.browser_action_start(api.ReadRequest(url="https://example.org"),"api-token","approval")
    assert result["data"]["approved_token"]=="approval"

def test_action_requires_approval_token(monkeypatch):
    monkeypatch.setenv("CHERRY_BROWSER_AGENT_TOKEN","api-token")
    monkeypatch.setenv("CHERRY_BROWSER_ACTION_APPROVAL_TOKEN","required-approval")
    try:
        api.browser_action(api.BrowserActionRequest(action="close",session_id="sid",approval_token=""),"api-token",None)
    except Exception as exc:
        assert getattr(exc,"status_code",None)==403
    else:
        raise AssertionError("Action approval token should be required")

def test_browser_action_inspect_is_authenticated(monkeypatch):
    monkeypatch.setenv("CHERRY_BROWSER_AGENT_TOKEN","api-token")
    monkeypatch.setattr(api,"act",lambda sid,action,token,target,text:{"session_id":sid,"action":action,"headings":[]})
    req=api.BrowserActionRequest(action="inspect",session_id="sid")
    result=api.browser_action(req,"api-token","approval")
    assert result["data"]["action"]=="inspect"
