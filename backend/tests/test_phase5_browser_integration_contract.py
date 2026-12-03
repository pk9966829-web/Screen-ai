from __future__ import annotations

from agent_runtime import CAPABILITIES, SENSITIVE_RECEIPT_CAPABILITIES
from companion_brain import IMPLEMENTED_EXECUTORS, _validate_plan_arguments


def test_phase3_browser_capabilities_are_reused_by_phase5_without_duplicate_desktop_executor():
    browser_capabilities = {
        "browser.open_tab",
        "browser.inspect",
        "browser.navigate",
        "browser.click_link",
        "browser.fill_search",
        "browser.verify_text",
        "browser.close_session",
    }
    assert browser_capabilities.issubset(CAPABILITIES)
    assert browser_capabilities.issubset(IMPLEMENTED_EXECUTORS["browser"])
    assert browser_capabilities.isdisjoint(IMPLEMENTED_EXECUTORS["desktop"])


def test_browser_mutations_remain_origin_approval_gated_and_sensitive_receipts():
    for capability in ("browser.navigate", "browser.click_link", "browser.fill_search", "browser.verify_text"):
        metadata = CAPABILITIES[capability]
        assert metadata["platforms"] == ["browser"]
        assert metadata["requires_permission"] is True
        assert metadata["requires_approval"] is True
        assert capability in SENSITIVE_RECEIPT_CAPABILITIES


def test_browser_read_only_capabilities_do_not_accept_unexpected_arguments():
    assert _validate_plan_arguments("browser.inspect", {})
    assert _validate_plan_arguments("browser.close_session", {})
    assert _validate_plan_arguments("browser.read_visible_page", {})
    assert not _validate_plan_arguments("browser.inspect", {"url": "https://example.com"})
    assert not _validate_plan_arguments("browser.close_session", {"session_id": "model-injected"})
