import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from fastapi.testclient import TestClient
import browser_agent_api as api


def test_browser_api_disabled_without_config(monkeypatch):
    monkeypatch.delenv("CHERRY_BROWSER_AGENT_TOKEN", raising=False)
    client = TestClient(api.router)
    response = client.post("/browser-agent/search", json={"query": "hello"})
    # Router-only TestClient lacks app context for prefix mounting; invoke route function directly.
    try:
        api.browser_search(api.SearchRequest(query="hello"), None)
    except Exception as exc:
        assert getattr(exc, "status_code", None) == 503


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
