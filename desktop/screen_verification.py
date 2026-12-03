"""Strict OCR-based state checks for explicitly requested post-action verification."""
from __future__ import annotations

import re
from typing import Any


def _tokens(value: str) -> list[str]:
    return re.findall(r"\w+", value.casefold(), flags=re.UNICODE)


def verify_expected_screen_text(
    observation: dict[str, Any],
    expected_text: str,
    *,
    minimum_confidence: int = 70,
    expected_application_name: str | None = None,
) -> dict[str, Any]:
    """Verify a contiguous exact token phrase in OCR regions above a confidence floor."""
    if not isinstance(observation, dict):
        raise ValueError("Screen observation must be an object.")
    if (not isinstance(expected_text, str) or not 1 <= len(expected_text.strip()) <= 200
            or any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in expected_text)):
        raise ValueError("Expected text must contain 1 to 200 characters without control characters.")
    if isinstance(minimum_confidence, bool) or not isinstance(minimum_confidence, int) or not 35 <= minimum_confidence <= 95:
        raise ValueError("Minimum OCR confidence must be an integer from 35 to 95.")

    expected_tokens = _tokens(expected_text.strip())
    if not expected_tokens:
        raise ValueError("Expected text must contain searchable letters or numbers.")

    app_name = observation.get("application_name")
    if expected_application_name is not None:
        if (not isinstance(expected_application_name, str) or not 1 <= len(expected_application_name.strip()) <= 128
                or any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in expected_application_name)):
            raise ValueError("Expected application name must contain 1 to 128 characters without control characters.")
        app_matches = isinstance(app_name, str) and app_name.casefold() == expected_application_name.strip().casefold()
        if not app_matches:
            return {
                "verified": False,
                "method": "foreground_app_and_ocr_exact_token_phrase",
                "detail": "The foreground executable did not match the expected application.",
                "expected_application_name": expected_application_name.strip(),
                "observed_application_name": app_name if isinstance(app_name, str) else None,
            }

    regions = observation.get("text_regions")
    if not isinstance(regions, list):
        regions = []
    # OCR regions are spatially distinct text blocks. Never stitch tokens
    # across region boundaries: adjacent regions can represent unrelated UI
    # labels, and their visual reading order is not guaranteed.
    matches: list[list[float]] = []
    width = len(expected_tokens)
    for region in regions[:30]:
        if not isinstance(region, dict) or not isinstance(region.get("text"), str):
            continue
        try:
            confidence = float(region.get("confidence"))
        except (TypeError, ValueError):
            continue
        if confidence < 0 or confidence > 100:
            continue
        words = _tokens(region["text"])
        for index in range(0, len(words) - width + 1):
            if words[index:index + width] == expected_tokens:
                matches.append([confidence] * width)

    if not matches:
        return {
            "verified": False,
            "method": "foreground_app_and_ocr_exact_token_phrase",
            "detail": "The expected text phrase was not found as a contiguous OCR token sequence.",
            "expected_text": expected_text.strip(),
            "minimum_confidence": minimum_confidence,
        }

    best = max(matches, key=lambda values: min(values))
    phrase_confidence = min(best)
    verified = phrase_confidence >= minimum_confidence
    return {
        "verified": verified,
        "method": "foreground_app_and_ocr_exact_token_phrase",
        "detail": (
            "The expected phrase was found in fresh foreground OCR with every phrase token meeting the confidence threshold."
            if verified else
            "The phrase was found, but at least one OCR token was below the required confidence threshold."
        ),
        "expected_text": expected_text.strip(),
        "minimum_confidence": minimum_confidence,
        "minimum_observed_confidence": phrase_confidence,
        "matched_occurrences": len(matches),
    }


def verify_expected_control(
    observation: dict[str, Any],
    expected_name: str,
    *,
    control_type: str | None = None,
    expected_application_name: str | None = None,
) -> dict[str, Any]:
    """Verify one unique visible, enabled UIA control using exact label normalization."""
    if not isinstance(observation, dict):
        raise ValueError("UI Automation observation must be an object.")
    if (not isinstance(expected_name, str) or not 1 <= len(expected_name.strip()) <= 160
            or any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in expected_name)):
        raise ValueError("Expected control label must contain 1 to 160 characters without control characters.")
    allowed_types = {"Button", "Hyperlink", "MenuItem", "TabItem", "CheckBox", "RadioButton"}
    if control_type is not None and control_type not in allowed_types:
        raise ValueError("Expected control type is not supported.")
    if expected_application_name is not None:
        if (not isinstance(expected_application_name, str) or not 1 <= len(expected_application_name.strip()) <= 128
                or any(ord(ch) < 32 or 127 <= ord(ch) <= 159 for ch in expected_application_name)):
            raise ValueError("Expected application name must contain 1 to 128 characters without control characters.")
        app_name = observation.get("application_name")
        if not isinstance(app_name, str) or app_name.casefold() != expected_application_name.strip().casefold():
            return {
                "verified": False,
                "method": "windows_uia_exact_unique_visible_enabled_control",
                "detail": "The foreground executable did not match the expected application; UI controls were not verified.",
                "expected_application_name": expected_application_name.strip(),
            }

    elements = observation.get("elements")
    if not isinstance(elements, list):
        elements = []
    # The Windows inspector caps normal observations at 60 controls and marks
    # truncation explicitly. A positive uniqueness claim is unsafe when the
    # full actionable-control set was not observed.
    if observation.get("truncated") is True:
        return {
            "verified": False,
            "method": "windows_uia_exact_unique_visible_enabled_control",
            "detail": "The UI Automation control list was truncated; uniqueness cannot be established and verification fails closed.",
            "expected_name": expected_name.strip(),
            "control_type": control_type,
            "matching_control_count": None,
            "observation_truncated": True,
        }
    normalized_expected = re.sub(r"\s+", " ", expected_name.strip()).casefold()
    matches = []
    for element in elements[:60]:
        if not isinstance(element, dict) or not isinstance(element.get("name"), str):
            continue
        normalized_name = re.sub(r"\s+", " ", element["name"].strip()).casefold()
        if normalized_name != normalized_expected:
            continue
        if control_type is not None and element.get("control_type") != control_type:
            continue
        if element.get("visible") is not True or element.get("enabled") is not True:
            continue
        matches.append(element)

    verified = len(matches) == 1
    detail = (
        "Exactly one visible and enabled accessible control matched the requested label and control type."
        if verified else
        "The expected label did not resolve to exactly one visible, enabled accessible control; missing or ambiguous matches fail closed."
    )
    result = {
        "verified": verified,
        "method": "windows_uia_exact_unique_visible_enabled_control",
        "detail": detail,
        "expected_name": expected_name.strip(),
        "control_type": control_type,
        "matching_control_count": len(matches),
    }
    if verified:
        result["matched_control"] = {
            "name": matches[0]["name"],
            "control_type": matches[0]["control_type"],
            "bounds": matches[0].get("bounds"),
            "coordinate_space": matches[0].get("coordinate_space"),
        }
    return result
