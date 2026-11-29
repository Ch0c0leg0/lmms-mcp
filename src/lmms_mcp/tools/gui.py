"""GUI automation MCP tools (best-effort, gated by configuration)."""

from __future__ import annotations

import time
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import GUIError, ValidationError
from ..gui import automation as gui


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings

    @mcp.tool(name="lmms_ui_list_windows", description="List LMMS windows.")
    def lmms_ui_list_windows() -> dict:
        settings.require_gui()
        return {"windows": gui.list_lmms_windows()}

    @mcp.tool(name="lmms_ui_inspect", description="Inspect an LMMS window by handle or title.")
    def lmms_ui_inspect(hwnd: int | None = None, title_contains: str | None = None) -> dict:
        settings.require_gui()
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
            "reason": "Qt controls are not exposed via Windows UI Automation in LMMS 1.2.2 (Qt 5.4.2). Use the XML-based tools instead.",
        }

    @mcp.tool(name="lmms_ui_read_control", description="Read a control value (not available via UIA).")
    def lmms_ui_read_control(hwnd: int, control_id: str) -> dict:
        return {"supported": False, "reason": "Qt controls are not exposed via Windows UI Automation."}

    @mcp.tool(name="lmms_ui_activate_control", description="Focus an LMMS window.")
    def lmms_ui_activate_control(hwnd: int | None = None, title_contains: str | None = None) -> dict:
        settings.require_gui()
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
        settings.require_gui()
        if not key:
            raise ValidationError("key is required")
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
        settings.require_gui()
        if not key:
            raise ValidationError("key is required")
        mods = [m.lower() for m in (modifiers or [])]
        unknown = [m for m in mods if m not in {"ctrl", "alt", "shift", "win"}]
        if unknown:
            raise ValidationError(f"Unknown modifier(s): {unknown}")
        if hwnd is None:
            hwnd = gui.find_lmms_window()
        if hwnd is None:
            raise GUIError("No LMMS window found")
        if not gui.focus_window(hwnd):
            raise GUIError("Could not focus LMMS window")
        if mods:
            gui.send_shortcut(mods, key)
        else:
            gui.send_keys(key)
        return {"hwnd": hwnd, "modifiers": mods, "key": key, "attempted": True}

    @mcp.tool(name="lmms_ui_read_dialog", description="List LMMS dialog-like windows.")
    def lmms_ui_read_dialog() -> dict:
        settings.require_gui()
        return {"windows": gui.list_lmms_windows()}

    @mcp.tool(name="lmms_open_project", description="Open a project file in LMMS (types the path into the file dialog).")
    def lmms_open_project(path: str) -> dict:
        settings.require_gui()
        settings.require_path(path, "GUI project open")
        p = Path(path).expanduser().resolve(strict=False)
        if not p.exists():
            raise GUIError(f"Project file not found: {path}")
        if p.suffix.lower() not in (".mmp", ".mmpz"):
            raise GUIError(f"Unsupported project format: {p.suffix}")

        main_window = gui.find_lmms_window()
        if main_window is None:
            raise GUIError("No LMMS window found")

        # A previous attempt may have left a file dialog open. Clear it first.
        for _ in range(3):
            dialog = gui.find_lmms_dialog()
            if dialog is None:
                break
            if gui.focus_window(dialog):
                gui.send_keys("{ESC}")
            time.sleep(0.25)

        if not gui.focus_window(main_window):
            raise GUIError("Could not focus LMMS window")
        gui.send_shortcut(["ctrl"], "o")

        dialog = None
        for _ in range(12):
            time.sleep(0.25)
            dialog = gui.find_lmms_dialog()
            if dialog is not None:
                break
        if dialog is None:
            raise GUIError("Project open dialog did not appear")
        if not gui.focus_window(dialog):
            raise GUIError("Could not focus the project open dialog")

        # Ctrl+L focuses Qt's location/filename field even when the dialog
        # opened with the file list selected.
        gui.send_shortcut(["ctrl"], "l")
        time.sleep(0.3)
        gui.send_shortcut(["ctrl"], "a")
        if gui.paste_text(str(p)):
            gui.send_shortcut(["ctrl"], "v")
        else:
            gui.send_keys(str(p))
        time.sleep(0.5)
        gui.send_keys("{ENTER}")
        time.sleep(1.0)

        for _ in range(16):
            time.sleep(0.25)
            if gui.find_lmms_dialog() is None:
                break
        else:
            raise GUIError("Project open dialog did not close")

        title = ""
        for _ in range(8):
            windows = [w for w in gui.list_lmms_windows() if w["hwnd"] == main_window]
            if windows:
                title = windows[0]["title"]
            if p.name.lower() in title.lower():
                break
            time.sleep(0.25)
        return {
            "attempted": True,
            "path": str(p),
            "window_title": title,
            "note": "Ctrl+O sent, path pasted into the dialog, Enter pressed.",
        }

    @mcp.tool(name="lmms_save_current_project", description="Save current project via Ctrl+S (best-effort).")
    def lmms_save_current_project() -> dict:
        settings.require_gui()
        settings.require_write()
        hwnd = gui.find_lmms_window()
        if hwnd is None:
            raise GUIError("No LMMS window found")
        if not gui.focus_window(hwnd):
            raise GUIError("Could not focus LMMS window")
        gui.send_shortcut(["ctrl"], "s")
        return {"attempted": True}

    @mcp.tool(name="lmms_transport", description="Transport control (Space toggles play/stop in the focused editor).")
    def lmms_transport(action: str = "toggle") -> dict:
        settings.require_gui()
        action = action.lower()
        if action not in {"play", "stop", "toggle"}:
            raise ValidationError(f"Unknown transport action: {action} (expected play, stop or toggle)")
        hwnd = gui.find_lmms_window()
        if hwnd is None:
            raise GUIError("No LMMS window found")
        if not gui.focus_window(hwnd):
            raise GUIError("Could not focus LMMS window")
        gui.send_keys(" ")
        return {
            "action": action,
            "attempted": True,
            "note": "Space toggles play/stop; state cannot be read without the native bridge.",
        }

    @mcp.tool(name="lmms_get_gui_state", description="Get GUI state (windows and process info).")
    def lmms_get_gui_state() -> dict:
        settings.require_gui()
        windows = gui.list_lmms_windows()
        return {"windows": windows, "lmms_running": bool(windows)}
