"""GUI automation MCP tools (best-effort)."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import GUIError
from ..gui import automation as gui


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    @mcp.tool(name="lmms_ui_list_windows", description="List LMMS windows.")
    def lmms_ui_list_windows() -> dict:
        return {"windows": gui.list_lmms_windows()}

    @mcp.tool(name="lmms_ui_inspect", description="Inspect an LMMS window by handle or title.")
    def lmms_ui_inspect(hwnd: int | None = None, title_contains: str | None = None) -> dict:
        if hwnd is None:
            hwnd = gui.find_lmms_window(title_contains)
        if hwnd is None:
            raise GUIError("No LMMS window found")
        wins = [w for w in gui.list_lmms_windows() if w["hwnd"] == hwnd]
        if not wins:
            raise GUIError("Window not found")
        return wins[0]

    @mcp.tool(name="lmms_ui_list_controls", description="UNSUPPORTED: Qt controls are not exposed via Windows UI Automation in this LMMS build.")
    def lmms_ui_list_controls(hwnd: int | None = None) -> dict:
        return {
            "controls": [],
            "supported": False,
            "reason": "Qt controls are not exposed via Windows UI Automation in LMMS 1.2.2 (Qt 5.4.2).",
        }

    @mcp.tool(name="lmms_ui_read_control", description="Read a control value (not available via UIA).")
    def lmms_ui_read_control(hwnd: int, control_id: str) -> dict:
        return {"supported": False, "reason": "Qt controls are not exposed via Windows UI Automation."}

    @mcp.tool(name="lmms_ui_activate_control", description="Focus an LMMS window.")
    def lmms_ui_activate_control(hwnd: int | None = None, title_contains: str | None = None) -> dict:
        if hwnd is None:
            hwnd = gui.find_lmms_window(title_contains)
        if hwnd is None:
            raise GUIError("No LMMS window found")
        ok = gui.focus_window(hwnd)
        return {"hwnd": hwnd, "focused": ok}

    @mcp.tool(name="lmms_ui_set_value", description="Set a value (not available via UIA).")
    def lmms_ui_set_value(hwnd: int, control_id: str, value: str) -> dict:
        return {"supported": False, "reason": "Qt controls are not exposed via Windows UI Automation."}

    @mcp.tool(name="lmms_ui_open_menu", description="Open a top-level menu via Alt+key (best-effort).")
    def lmms_ui_open_menu(hwnd: int | None = None, key: str = "f") -> dict:
        if hwnd is None:
            hwnd = gui.find_lmms_window()
        if hwnd is None:
            raise GUIError("No LMMS window found")
        if not gui.focus_window(hwnd):
            raise GUIError("Could not focus LMMS window")
        gui.send_shortcut(["alt"], key)
        return {"hwnd": hwnd, "menu_key": key, "attempted": True}

    @mcp.tool(name="lmms_ui_execute_action", description="Execute a keyboard shortcut (best-effort).")
    def lmms_ui_execute_action(hwnd: int | None = None, modifiers: list[str] | None = None, key: str = "") -> dict:
        if hwnd is None:
            hwnd = gui.find_lmms_window()
        if hwnd is None:
            raise GUIError("No LMMS window found")
        if not gui.focus_window(hwnd):
            raise GUIError("Could not focus LMMS window")
        mods = modifiers or []
        if mods:
            gui.send_shortcut(mods, key)
        else:
            gui.send_keys(key)
        return {"hwnd": hwnd, "attempted": True}

    @mcp.tool(name="lmms_ui_read_dialog", description="List LMMS dialog-like windows.")
    def lmms_ui_read_dialog() -> dict:
        # Qt windows do not expose dialog class names via Win32; return all visible windows
        # so the caller can identify dialogs by title.
        return {"windows": gui.list_lmms_windows()}

    @mcp.tool(name="lmms_open_project", description="Open a project file in LMMS (types the path into the file dialog).")
    def lmms_open_project(path: str) -> dict:
        import ctypes
        import time

        from pathlib import Path as _Path

        p = _Path(path)
        if not p.exists():
            raise GUIError(f"Project file not found: {path}")
        if p.suffix.lower() not in (".mmp", ".mmpz"):
            raise GUIError(f"Unsupported project format: {p.suffix}")
        hwnd = gui.find_lmms_window()
        if hwnd is None:
            raise GUIError("No LMMS window found")
        if not gui.focus_window(hwnd):
            raise GUIError("Could not focus LMMS window")
        gui.send_shortcut(["ctrl"], "o")
        time.sleep(1.0)
        gui.send_keys(str(p))
        time.sleep(0.3)
        user32 = ctypes.windll.user32
        user32.keybd_event(0x0D, 0, 0, 0)
        time.sleep(0.02)
        user32.keybd_event(0x0D, 0, 2, 0)
        return {"attempted": True, "path": str(p), "note": "Ctrl+O sent, path typed, Enter pressed."}

    @mcp.tool(name="lmms_save_current_project", description="Save current project via Ctrl+S (best-effort).")
    def lmms_save_current_project() -> dict:
        hwnd = gui.find_lmms_window()
        if hwnd is None:
            raise GUIError("No LMMS window found")
        if not gui.focus_window(hwnd):
            raise GUIError("Could not focus LMMS window")
        gui.send_shortcut(["ctrl"], "s")
        return {"attempted": True}

    @mcp.tool(name="lmms_transport", description="Transport control (best-effort; Space toggles play/stop in focused editor).")
    def lmms_transport(action: str = "play") -> dict:
        hwnd = gui.find_lmms_window()
        if hwnd is None:
            raise GUIError("No LMMS window found")
        if not gui.focus_window(hwnd):
            raise GUIError("Could not focus LMMS window")
        if action.lower() in ("play", "stop", "toggle"):
            gui.send_keys(" ")
        return {"action": action, "attempted": True}

    @mcp.tool(name="lmms_get_gui_state", description="Get GUI state (windows and process info).")
    def lmms_get_gui_state() -> dict:
        return {"windows": gui.list_lmms_windows(), "lmms_running": bool(gui.list_lmms_windows())}