from __future__ import annotations

from agent_runtime import CAPABILITIES, SENSITIVE_RECEIPT_CAPABILITIES
from companion_brain import IMPLEMENTED_EXECUTORS, _validate_plan_arguments


def test_named_ui_click_is_high_risk_and_requires_approval():
    capability = CAPABILITIES["device.ui.click_named_element"]
    assert capability["platforms"] == ["desktop"]
    assert capability["risk"] == "high"
    assert capability["requires_permission"] is True
    assert capability["requires_approval"] is True
    assert capability["reversible"] is False
    assert "device.ui.click_named_element" in SENSITIVE_RECEIPT_CAPABILITIES


def test_named_ui_click_planner_requires_exact_safe_label_contract():
    assert _validate_plan_arguments("device.ui.click_named_element", {"name": "Save"})
    assert _validate_plan_arguments(
        "device.ui.click_named_element", {"name": "Save", "control_type": "Button"}
    )
    assert not _validate_plan_arguments("device.ui.click_named_element", {"name": "Delete account"})
    assert not _validate_plan_arguments("device.ui.click_named_element", {"name": "Submit"})
    assert not _validate_plan_arguments("device.ui.click_named_element", {"name": "Save", "control_type": "Edit"})
    assert not _validate_plan_arguments("device.ui.click_named_element", {"name": "Save", "extra": True})
    assert "device.ui.click_named_element" in IMPLEMENTED_EXECUTORS["desktop"]
