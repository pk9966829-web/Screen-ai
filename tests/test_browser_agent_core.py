import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

import browser_agent_core as core


def test_query_validation_bounds_and_controls():
    assert core.validate_query("  test search  ") == "test search"
    for bad in ("", "x" * 301, "hi\\nthere", None):
        try:
            core.validate_query(bad)
        except core.BrowserAgentError:
            pass
        else:
            raise AssertionError(f"accepted invalid query: {bad!r}")


def test_url_validation_blocks_unsafe_schemes_and_credentials(monkeypatch):
    monkeypatch.setattr(core, "_host_is_public", lambda host: True)
    assert core.validate_public_https_url("https://example.com/path") == "https://example.com/path"
    for bad in ("http://example.com", "file:///etc/passwd", "javascript:alert(1)",
                "https://user:pass@example.com", "not a URL"):
        try:
            core.validate_public_https_url(bad)
        except core.BrowserAgentError:
            pass
        else:
            raise AssertionError(f"accepted unsafe URL: {bad}")


def test_public_host_validation_rejects_local_and_private(monkeypatch):
    monkeypatch.setattr(core, "_host_is_public", lambda host: host not in {"localhost", "127.0.0.1", "internal.test"})
    for bad in ("https://localhost", "https://127.0.0.1", "https://internal.test"):
        try:
            core.validate_public_https_url(bad)
        except core.BrowserAgentError:
            pass
        else:
            raise AssertionError(f"accepted private destination: {bad}")
