"""Windows helper for computing how long the user has been idle.

Wraps the Win32 ``GetLastInputInfo`` API. Kept in its own module so the
collector stays readable and so a future macOS/Linux implementation can
swap in a matching ``get_idle_seconds`` function.
"""
from __future__ import annotations

import ctypes
from ctypes import Structure, byref, sizeof, wintypes


class _LASTINPUTINFO(Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def get_idle_seconds() -> float:
    """Seconds since the last keyboard or mouse input on Windows."""
    lii = _LASTINPUTINFO()
    lii.cbSize = sizeof(_LASTINPUTINFO)
    if not ctypes.windll.user32.GetLastInputInfo(byref(lii)):
        return 0.0
    millis_now = ctypes.windll.kernel32.GetTickCount()
    return max(0.0, (millis_now - lii.dwTime) / 1000.0)


def classify_state(idle_seconds: float, idle_threshold: float) -> str:
    """Return ``'online'`` when input is recent, ``'idle'`` otherwise."""
    return "idle" if idle_seconds >= idle_threshold else "online"
