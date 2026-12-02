from __future__ import annotations

import pytest

from desktop.screen_vision import ScreenVisionError, capture_foreground_ocr


def test_visual_capture_is_windows_only(monkeypatch):
    monkeypatch.setattr("desktop.screen_vision.os.name", "posix")
    with pytest.raises(ScreenVisionError, match="Windows only"):
        capture_foreground_ocr()
