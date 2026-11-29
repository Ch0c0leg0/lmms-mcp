"""Python client for the (optional) LMMS native bridge."""

from __future__ import annotations

import json
import time
from typing import Any

from ..core.errors import BridgeError

PIPE_NAME = r"\\.\pipe\lmms-mcp-bridge"

try:
    import win32file
    import pywintypes
except Exception:  # pragma: no cover
    win32file = None
    pywintypes = None


def pipe_exists(pipe_name: str = PIPE_NAME) -> bool:
    """Return True when a native bridge pipe can be opened (no persistent client)."""
    if win32file is None:
        return False
    try:
        handle = win32file.CreateFile(
            pipe_name,
            win32file.GENERIC_READ | win32file.GENERIC_WRITE,
            0,
            None,
            win32file.OPEN_EXISTING,
            0,
            None,
        )
    except Exception:
        return False
    try:
        win32file.CloseHandle(handle)
    except Exception:
        pass
    return True


class BridgeClient:
    def __init__(self, pipe_name: str = PIPE_NAME):
        self.pipe_name = pipe_name
        self.handle = None

    def connect(self, timeout_ms: int = 2000) -> bool:
        if win32file is None:
            raise BridgeError("pywin32 not available")
        deadline = time.time() + timeout_ms / 1000.0
        while time.time() < deadline:
            try:
                self.handle = win32file.CreateFile(
                    self.pipe_name,
                    win32file.GENERIC_READ | win32file.GENERIC_WRITE,
                    0,
                    None,
                    win32file.OPEN_EXISTING,
                    0,
                    None,
                )
                return True
            except pywintypes.error:
                time.sleep(0.1)
        raise BridgeError(f"Could not connect to bridge pipe: {self.pipe_name}")

    def close(self) -> None:
        if self.handle is not None:
            try:
                win32file.CloseHandle(self.handle)
            except Exception:
                pass
            self.handle = None

    def call(self, operation: str, target: str | None = None, params: dict[str, Any] | None = None, timeout_ms: int = 5000) -> dict[str, Any]:
        if self.handle is None:
            raise BridgeError("Bridge not connected")
        from .protocol import BridgeRequest, BridgeResponse

        req = BridgeRequest(operation=operation, target=target, params=params or {}, timeout_ms=timeout_ms)
        data = (req.to_json() + "\n").encode("utf-8")
        win32file.WriteFile(self.handle, data)
        # read until newline
        buf = b""
        deadline = time.time() + timeout_ms / 1000.0
        while b"\n" not in buf and time.time() < deadline:
            try:
                hr, chunk = win32file.ReadFile(self.handle, 65536)
                buf += chunk
            except pywintypes.error as exc:
                raise BridgeError(f"Read failed: {exc}")
        if b"\n" not in buf:
            raise BridgeError("Bridge response timeout")
        line = buf.split(b"\n", 1)[0].decode("utf-8")
        resp = BridgeResponse.from_json(line)
        if not resp.success:
            raise BridgeError(f"Bridge error: {resp.error}")
        return {"request_id": resp.request_id, "result": resp.result, "metadata": resp.metadata}