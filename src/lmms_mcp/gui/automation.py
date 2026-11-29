"""Windows GUI automation helpers for LMMS (best-effort).

``pywin32`` is optional: when it is not installed the server still starts and
falls back to plain ``ctypes`` calls, so GUI tools remain usable (or fail with
a clear error) instead of breaking the whole MCP server at import time.
"""

from __future__ import annotations

import ctypes
import time
from pathlib import Path
from typing import Any

import psutil

try:  # pragma: no cover - depends on the host installation
    import win32con
    import win32gui
    import win32process

    _HAS_PYWIN32 = True
except ImportError:  # pragma: no cover - exercised on non-Windows hosts
    win32con = win32gui = win32process = None
    _HAS_PYWIN32 = False


class _RECT(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_long),
        ("top", ctypes.c_long),
        ("right", ctypes.c_long),
        ("bottom", ctypes.c_long),
    ]


def _user32():
    if not hasattr(ctypes, "windll"):
        raise RuntimeError("GUI automation requires Windows")
    return ctypes.windll.user32


def _kernel32():
    if not hasattr(ctypes, "windll"):
        raise RuntimeError("GUI automation requires Windows")
    return ctypes.windll.kernel32


def _lmms_pids() -> set[int]:
    pids: set[int] = set()
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            name = proc.info["name"] or ""
            if "lmms" in name.lower():
                pids.add(proc.info["pid"])
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return pids


def _enumerate_windows() -> list[dict[str, Any]]:
    """Return visible top-level windows with their pid/title/class/rect."""
    user32 = _user32()
    windows: list[dict[str, Any]] = []

    if _HAS_PYWIN32:

        def callback(hwnd, _acc):
            if not win32gui.IsWindowVisible(hwnd):
                return True
            try:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
            except Exception:
                return True
            windows.append(
                {
                    "hwnd": hwnd,
                    "title": win32gui.GetWindowText(hwnd),
                    "class": win32gui.GetClassName(hwnd),
                    "rect": list(win32gui.GetWindowRect(hwnd)),
                    "pid": pid,
                }
            )
            return True

        win32gui.EnumWindows(callback, None)
        return windows

    # ctypes fallback (no pywin32 installed).
    enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)

    def callback(hwnd, _lparam):
        if not user32.IsWindowVisible(hwnd):
            return True
        pid = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
        length = user32.GetWindowTextLengthW(hwnd)
        title = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(hwnd, title, length + 1)
        class_name = ctypes.create_unicode_buffer(256)
        user32.GetClassNameW(hwnd, class_name, 256)
        rect = _RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        windows.append(
            {
                "hwnd": int(hwnd),
                "title": title.value,
                "class": class_name.value,
                "rect": [rect.left, rect.top, rect.right, rect.bottom],
                "pid": pid.value,
            }
        )
        return True

    user32.EnumWindows(enum_proc(callback), 0)
    return windows


def list_lmms_windows() -> list[dict[str, Any]]:
    pids = _lmms_pids()
    if not pids:
        return []
    return [w for w in _enumerate_windows() if w["pid"] in pids]


def find_lmms_window(title_contains: str | None = None) -> int | None:
    wins = list_lmms_windows()
    # LMMS exposes tooltips and transient Qt windows with the generic title
    # "lmms".  Only a top-level Qt window whose title names LMMS is a usable
    # main window for shortcuts such as Ctrl+O.
    main_windows = [
        w
        for w in wins
        if w.get("class") == "Qt5QWindowIcon" and "lmms" in w.get("title", "").lower()
    ]
    candidates = main_windows or wins
    if title_contains:
        for w in candidates:
            if title_contains.lower() in w["title"].lower():
                return w["hwnd"]
    if candidates:
        return candidates[0]["hwnd"]
    return None


def find_lmms_dialog() -> int | None:
    """Return the largest visible LMMS file dialog, if one is open."""
    keywords = ("open", "ouvrir", "save", "enregistrer", "import", "importer")
    candidates = []
    for window in list_lmms_windows():
        title = window["title"].lower()
        if not any(word in title for word in keywords):
            continue
        rect = window["rect"]
        area = max(0, rect[2] - rect[0]) * max(0, rect[3] - rect[1])
        candidates.append((area, window["hwnd"]))
    if not candidates:
        return None
    return max(candidates)[1]


def focus_window(hwnd: int) -> bool:
    """Bring an LMMS window forward, working around Windows foreground locks.

    ``SetForegroundWindow`` is restricted when the calling process did not
    receive the last user input. Attach this thread to the foreground window's
    thread, retry briefly, and synthesise Alt as a last resort. Windows can
    also apply the foreground change asynchronously, so success is determined
    from ``GetForegroundWindow`` rather than the ``SetForegroundWindow`` result.
    """
    try:
        user32 = _user32()
        kernel32 = _kernel32()
        target = int(hwnd)
        pointer = ctypes.c_void_p(target)

        user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
        user32.ShowWindow.restype = ctypes.c_bool
        user32.GetForegroundWindow.restype = ctypes.c_void_p
        user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        user32.GetWindowThreadProcessId.restype = ctypes.c_ulong
        user32.AttachThreadInput.argtypes = [ctypes.c_ulong, ctypes.c_ulong, ctypes.c_bool]
        user32.AttachThreadInput.restype = ctypes.c_bool
        user32.BringWindowToTop.argtypes = [ctypes.c_void_p]
        user32.BringWindowToTop.restype = ctypes.c_bool
        user32.SetForegroundWindow.argtypes = [ctypes.c_void_p]
        user32.SetForegroundWindow.restype = ctypes.c_bool
        user32.keybd_event.argtypes = [ctypes.c_byte, ctypes.c_byte, ctypes.c_ulong, ctypes.c_void_p]
        user32.keybd_event.restype = None

        user32.ShowWindow(pointer, 9)  # SW_RESTORE
        foreground = int(user32.GetForegroundWindow() or 0)
        foreground_tid = (
            int(user32.GetWindowThreadProcessId(ctypes.c_void_p(foreground), None) or 0)
            if foreground
            else 0
        )
        current_tid = int(kernel32.GetCurrentThreadId())
        attached = False
        if foreground_tid and foreground_tid != current_tid:
            attached = bool(user32.AttachThreadInput(current_tid, foreground_tid, True))
        try:
            user32.BringWindowToTop(pointer)
            for attempt in range(4):
                user32.SetForegroundWindow(pointer)
                time.sleep(0.15)
                if int(user32.GetForegroundWindow() or 0) == target:
                    break
                if attempt == 1:
                    user32.keybd_event(0x12, 0, 0, 0)  # Alt down
                    try:
                        user32.SetForegroundWindow(pointer)
                        time.sleep(0.15)
                    finally:
                        user32.keybd_event(0x12, 0, 2, 0)  # Alt up
        finally:
            if attached:
                user32.AttachThreadInput(current_tid, foreground_tid, False)
        time.sleep(0.2)
        return int(user32.GetForegroundWindow() or 0) == target
    except Exception:
        return False


def paste_text(text: str) -> bool:
    """Put ``text`` in the clipboard and press Ctrl+V.

    Typing a Windows path character by character is unreliable in Qt file
    dialogs (accents, backslashes and keyboard layout can change the result).
    Pasting the path avoids those issues entirely.  Returns ``False`` when no
    clipboard implementation is available so callers can fall back to typing.
    """
    try:
        import win32clipboard  # type: ignore[import-not-found]

        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardText(str(text))
        finally:
            win32clipboard.CloseClipboard()
        return True
    except Exception:
        return False


def send_keys(keys: str) -> bool:
    """Type characters using VkKeyScan, with support for a few {SPECIAL} keys."""
    user32 = _user32()
    special = {
        "ENTER": 0x0D,
        "TAB": 0x09,
        "ESC": 0x1B,
        "BACKSPACE": 0x08,
        "DELETE": 0x2E,
        "UP": 0x26,
        "DOWN": 0x28,
        "LEFT": 0x25,
        "RIGHT": 0x27,
    }
    i = 0
    while i < len(keys):
        if keys[i] == "{":
            end = keys.find("}", i)
            if end == -1:
                break
            token = keys[i + 1 : end].upper()
            vk = special.get(token)
            if vk is not None:
                user32.keybd_event(vk, 0, 0, 0)
                time.sleep(0.02)
                user32.keybd_event(vk, 0, 2, 0)
                time.sleep(0.02)
            i = end + 1
            continue
        vk = user32.VkKeyScanW(ord(keys[i]))
        if vk != -1:
            scan = (vk >> 8) & 0xFF
            base = vk & 0xFF
            shift = (vk >> 8) & 0xFF
            if shift & 1:
                user32.keybd_event(0x10, 0, 0, 0)
            user32.keybd_event(base, scan, 0, 0)
            time.sleep(0.02)
            user32.keybd_event(base, scan, 2, 0)
            if shift & 1:
                user32.keybd_event(0x10, 0, 2, 0)
            time.sleep(0.02)
        i += 1
    return True


def send_shortcut(modifiers: list[str], key: str) -> bool:
    user32 = _user32()
    mod_vks = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10, "win": 0x5B}
    pressed: list[int] = []
    for mod in modifiers:
        vk = mod_vks.get(mod.lower())
        if vk:
            user32.keybd_event(vk, 0, 0, 0)
            pressed.append(vk)
            time.sleep(0.02)
    if key:
        if key.upper() in {"ENTER", "TAB", "ESC", "DELETE", "UP", "DOWN", "LEFT", "RIGHT"}:
            send_keys("{" + key.upper() + "}")
        else:
            vk = user32.VkKeyScanW(ord(key[0]))
            k = vk & 0xFF
            user32.keybd_event(k, 0, 0, 0)
            time.sleep(0.02)
            user32.keybd_event(k, 0, 2, 0)
            time.sleep(0.02)
    for vk in reversed(pressed):
        user32.keybd_event(vk, 0, 2, 0)
        time.sleep(0.02)
    return True
