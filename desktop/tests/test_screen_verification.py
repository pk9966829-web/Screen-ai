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
        ("\\n", 70),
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
