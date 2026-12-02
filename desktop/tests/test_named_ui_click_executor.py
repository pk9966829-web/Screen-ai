from __future__ import annotations

import pytest

from desktop.executor import UnsupportedCapability
from desktop.tests.test_executor import make_executor


def test_named_ui_click_requires_exact_label_and_supported_optional_type():
    executor, _, _ = make_executor()
    command, specification = executor._build_command({
        "capability": "device.ui.click_named_element",
        "arguments": {"name": "Save", "control_type": "Button"},
    })
    assert "Save" in command
    assert specification == {
        "kind": "ui_click_named_element", "name": "Save", "control_type": "Button",
    }
    _, without_type = executor._build_command({
        "capability": "device.ui.click_named_element",
        "arguments": {"name": "Save"},
    })
    assert without_type == {
        "kind": "ui_click_named_element", "name": "Save", "control_type": None,
    }
    for arguments in (
        {},
        {"name": ""},
        {"name": "Save", "control_type": "Edit"},
        {"name": "Save", "extra": True},
        {"name": "x" * 161},
    ):
        with pytest.raises(UnsupportedCapability):
            executor._build_command({
                "capability": "device.ui.click_named_element",
                "arguments": arguments,
            })
