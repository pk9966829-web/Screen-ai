"""Consent-gated, foreground-window-only OCR for Windows screen understanding."""
from __future__ import annotations

import ctypes
import os
from typing import Any


class ScreenVisionError(RuntimeError):
    pass


def capture_foreground_ocr() -> dict[str, Any]:
    """Return bounded local OCR for the active window; never persist the screenshot."""
    if os.name != "nt":
        raise ScreenVisionError("Visual screen capture is available only on Windows.")
    try:
        from PIL import ImageGrab
        import pytesseract
        from pytesseract import Output
        from ctypes import wintypes
    except ImportError as exc:
        raise ScreenVisionError(
            "Install Pillow, pytesseract, and the Tesseract OCR engine to use visual understanding."
        ) from exc

    user32 = ctypes.windll.user32
    user32.GetForegroundWindow.restype = wintypes.HWND
    user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    user32.GetWindowTextW.restype = ctypes.c_int
    user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetWindowRect.restype = wintypes.BOOL
    user32.MessageBoxW.argtypes = [wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.UINT]
    user32.MessageBoxW.restype = ctypes.c_int

    hwnd = user32.GetForegroundWindow()
    if not hwnd:
        raise ScreenVisionError("No foreground application is available.")
    title_buffer = ctypes.create_unicode_buffer(512)
    title_length = user32.GetWindowTextW(hwnd, title_buffer, len(title_buffer))
    title = title_buffer.value[:max(0, title_length)].strip()
    if not title or "cherry ai" in title.casefold() or "vosi" in title.casefold():
        raise ScreenVisionError("Refusing to capture CHERRY AI or an unidentified window.")

    rect = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(rect)):
        raise ScreenVisionError("Foreground window bounds could not be read.")
    left, top, right, bottom = map(int, (rect.left, rect.top, rect.right, rect.bottom))
    width, height = right - left, bottom - top
    if width < 80 or height < 60 or width > 7680 or height > 4320 or width * height > 20_000_000:
        raise ScreenVisionError("Foreground window dimensions exceed safe capture bounds.")

    prompt = (
        f'Capture "{title}" temporarily for local OCR? The screenshot stays in memory and is discarded. '
        "Only up to 4,000 OCR characters and 30 text regions are sent to CHERRY AI and retained "
        "in this task receipt for up to one hour. Do not continue if sensitive information is visible."
    )
    flags = 0x00000004 | 0x00000030 | 0x00040000
    if user32.MessageBoxW(hwnd, prompt, "Approve CHERRY AI visual screen understanding", flags) != 6:
        raise ScreenVisionError("Local Windows user declined visual screen capture.")
    if user32.GetForegroundWindow() != hwnd:
        raise ScreenVisionError("Foreground app changed after approval; capture cancelled.")

    image = None
    try:
        image = ImageGrab.grab(bbox=(left, top, right, bottom), all_screens=True)
        if user32.GetForegroundWindow() != hwnd:
            raise ScreenVisionError("Foreground app changed during capture; screenshot discarded.")
        data = pytesseract.image_to_data(image, output_type=Output.DICT, config="--psm 6")
        regions: list[dict[str, Any]] = []
        words: list[str] = []
        total = 0
        for index, raw in enumerate(data.get("text", [])):
            word = str(raw).strip()[:64]
            if not word or total + len(word) > 4000:
                continue
            x, y, w, h = (int(data[key][index]) for key in ("left", "top", "width", "height"))
            if w <= 0 or h <= 0:
                continue
            regions.append({
                "text": word,
                "bounds": {"left": x, "top": y, "right": x + w, "bottom": y + h},
            })
            words.append(word)
            total += len(word) + 1
            if len(regions) >= 30:
                break
        if user32.GetForegroundWindow() != hwnd:
            raise ScreenVisionError("Foreground app changed during OCR; results discarded.")
        return {
            "success": True,
            "observation": {
                "window_title": title[:200],
                "text": " ".join(words)[:4000],
                "regions": regions,
                "region_count": len(regions),
                "method": "foreground_window_local_tesseract_ocr",
                "screenshot_retained": False,
                "limitations": "OCR can misread text and does not verify application state. Review observations before acting.",
            },
        }
    finally:
        if image is not None:
            image.close()
