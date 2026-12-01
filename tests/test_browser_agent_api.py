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
