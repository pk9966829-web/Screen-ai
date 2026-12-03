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
    words: list[tuple[str, float]] = []
    for region in regions[:30]:
        if not isinstance(region, dict) or not isinstance(region.get("text"), str):
            continue
        try:
            confidence = float(region.get("confidence"))
        except (TypeError, ValueError):
            continue
        if confidence < 0 or confidence > 100:
            continue
        for token in _tokens(region["text"]):
            words.append((token, confidence))

    width = len(expected_tokens)
    matches = []
    for index in range(0, len(words) - width + 1):
        window = words[index:index + width]
        if [word for word, _ in window] == expected_tokens:
            confidence_values = [confidence for _, confidence in window]
            matches.append(confidence_values)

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
