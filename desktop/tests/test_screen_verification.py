from __future__ import annotations

import pytest

from desktop.screen_verification import verify_expected_screen_text


def _observation(words, application_name="notepad.exe"):
    return {
        "application_name": application_name,
        "text_regions": [
            {"text": word, "confidence": confidence}
            for word, confidence in words
        ],
    }


def test_verifies_contiguous_exact_phrase_only_when_every_token_confident():
    result = verify_expected_screen_text(
        _observation([("Saved", 92.0), ("successfully", 88.0), ("today", 99.0)]),
        "Saved successfully",
        minimum_confidence=80,
        expected_application_name="Notepad.exe",
    )
    assert result["verified"] is True
    assert result["minimum_observed_confidence"] == 88.0
    assert result["matched_occurrences"] == 1


def test_phrase_verification_rejects_noncontiguous_and_low_confidence_words():
    separated = verify_expected_screen_text(
        _observation([("Saved", 95.0), ("today", 95.0), ("successfully", 95.0)]),
        "Saved successfully",
    )
    assert separated["verified"] is False
    assert "not found" in separated["detail"]

    low_confidence = verify_expected_screen_text(
        _observation([("Saved", 95.0), ("successfully", 54.0)]),
        "Saved successfully",
        minimum_confidence=70,
    )
    assert low_confidence["verified"] is False
    assert low_confidence["minimum_observed_confidence"] == 54.0
    assert "below" in low_confidence["detail"]


def test_phrase_verification_rejects_wrong_foreground_application():
    result = verify_expected_screen_text(
        _observation([("Saved", 99.0)], "chrome.exe"),
        "Saved",
        expected_application_name="notepad.exe",
    )
    assert result["verified"] is False
    assert "foreground executable" in result["detail"]


@pytest.mark.parametrize(
    ("expected_text", "minimum_confidence"),
    [
        ("", 70),
        ("x" * 201, 70),
        ("\n", 70),
        ("Saved", 34),
        ("Saved", 96),
        ("Saved", True),
    ],
)
def test_phrase_verification_rejects_invalid_criteria(expected_text, minimum_confidence):
    with pytest.raises(ValueError):
        verify_expected_screen_text(
            _observation([("Saved", 99.0)]),
            expected_text,
            minimum_confidence=minimum_confidence,
        )


def _uia_observation(elements, application_name="notepad.exe"):
    return {"application_name": application_name, "elements": elements}


def _element(name, control_type="Button", enabled=True, visible=True):
    return {
        "name": name,
        "control_type": control_type,
        "enabled": enabled,
        "visible": visible,
        "bounds": {"left": 0, "top": 0, "right": 20, "bottom": 20},
        "coordinate_space": "absolute_screen_pixels",
    }


def test_ui_control_verifier_matches_exact_unique_visible_enabled_control():
    from desktop.screen_verification import verify_expected_control

    result = verify_expected_control(
        _uia_observation([_element("Save   As")]),
        " save as ",
        expected_application_name="Notepad.EXE",
    )
    assert result["verified"] is True
    assert result["matching_control_count"] == 1
    assert result["matched_control"]["name"] == "Save   As"


def test_ui_control_verifier_fails_closed_for_duplicate_missing_or_inaccessible_controls():
    from desktop.screen_verification import verify_expected_control

    duplicate = verify_expected_control(
        _uia_observation([_element("Save"), _element("Save", "MenuItem")]),
        "Save",
    )
    assert duplicate["verified"] is False
    assert duplicate["matching_control_count"] == 2

    missing = verify_expected_control(_uia_observation([_element("Cancel")]), "Save")
    assert missing["verified"] is False
    assert missing["matching_control_count"] == 0

    disabled = verify_expected_control(_uia_observation([_element("Save", enabled=False)]), "Save")
    assert disabled["verified"] is False
    hidden = verify_expected_control(_uia_observation([_element("Save", visible=False)]), "Save")
    assert hidden["verified"] is False


def test_ui_control_verifier_fails_closed_when_observation_is_truncated():
    from desktop.screen_verification import verify_expected_control

    observation = _uia_observation([_element("Save")])
    observation["truncated"] = True
    result = verify_expected_control(observation, "Save")
    assert result["verified"] is False
    assert result["matching_control_count"] is None
    assert result["observation_truncated"] is True
    assert "truncated" in result["detail"]


def test_ui_control_verifier_binds_optional_type_and_foreground_app():
    from desktop.screen_verification import verify_expected_control

    typed = verify_expected_control(
        _uia_observation([_element("Save", "MenuItem"), _element("Save", "Button")]),
        "Save",
        control_type="Button",
        expected_application_name="notepad.exe",
    )
    assert typed["verified"] is True
    assert typed["matched_control"]["control_type"] == "Button"

    wrong_app = verify_expected_control(
        _uia_observation([_element("Save")], "chrome.exe"),
        "Save",
        expected_application_name="notepad.exe",
    )
    assert wrong_app["verified"] is False
    assert "did not match" in wrong_app["detail"]


@pytest.mark.parametrize(
    ("expected_name", "control_type"),
    [
        ("", None),
        ("x" * 161, None),
        ("Save\nDelete", None),
        ("Save", "Edit"),
    ],
)
def test_ui_control_verifier_rejects_malformed_criteria(expected_name, control_type):
    from desktop.screen_verification import verify_expected_control

    with pytest.raises(ValueError):
        verify_expected_control(
            _uia_observation([_element("Save")]),
            expected_name,
            control_type=control_type,
        )
