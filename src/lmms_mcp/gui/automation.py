"""Windows GUI automation helpers for LMMS (best-effort)."""

from __future__ import annotations

import ctypes
import time
from pathlib import Path
from typing import Any

import win32con
import win32gui
import win32process

import psutil


def list_lmms_windows() -> list[dict[str, Any]]:
    result = []
    for proc in psutil.process_iter(["pid", "name"]):
        try:
            if not proc.info["name"] or "lmms" not in proc.info["name"].lower():
                continue
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
        pid = proc.info["pid"]

        def cb(hwnd, acc):
            if win32gui.IsWindowVisible(hwnd):
                try:
                    _, wpid = win32process.GetWindowThreadProcessId(hwnd)
                except Exception:
                    return True
                if wpid == pid:
                    acc.append(
                        {
                            "hwnd": hwnd,
                            "title": win32gui.GetWindowText(hwnd),
                            "class": win32gui.GetClassName(hwnd),
                            "rect": list(win32gui.GetWindowRect(hwnd)),
                            "pid": pid,
                        }
                    )
            return True

        acc: list[dict] = []
        win32gui.EnumWindows(cb, acc)
        result.extend(acc)
    return result


def find_lmms_window(title_contains: str | None = None) -> int | None:
    wins = list_lmms_windows()
    if title_contains:
        for w in wins:
            if title_contains.lower() in w["title"].lower():
                return w["hwnd"]
    if wins:
        return wins[0]["hwnd"]
    return None


def focus_window(hwnd: int) -> bool:
    try:
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
        time.sleep(0.2)
        return win32gui.GetForegroundWindow() == hwnd
    except Exception:
        return False


def send_keys(keys: str) -> bool:
    # Simple support for a few special keys in braces
    # Use VkKeyScan for characters
    user32 = ctypes.windll.user32
    for ch in keys:
        if ch == "{":
            # ignore complex for now
            continue
        vk = user32.VkKeyScanW(ord(ch))
        if vk == -1:
            continue
        scan = (vk >> 8) & 0xff
        vk = vk & 0xff
        # key down
        user32.keybd_event(vk, scan, 0, 0)
        time.sleep(0.02)
        user32.keybd_event(vk, scan, 2, 0)
        time.sleep(0.02)
    return True


def send_shortcut(modifiers: list[str], key: str) -> bool:
    user32 = ctypes.windll.user32
    mod_vks = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10}
    pressed = []
    for m in modifiers:
        vk = mod_vks.get(m.lower())
        if vk:
            user32.keybd_event(vk, 0, 0, 0)
            pressed.append(vk)
            time.sleep(0.02)
    vk = user32.VkKeyScanW(ord(key[0]) if key else 0)
    k = vk & 0xff
    user32.keybd_event(k, 0, 0, 0)
    time.sleep(0.02)
    user32.keybd_event(k, 0, 2, 0)
    time.sleep(0.02)
    for vk in reversed(pressed):
        user32.keybd_event(vk, 0, 2, 0)
        time.sleep(0.02)
    return True