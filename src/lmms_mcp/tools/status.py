"""lmms_get_status tool."""

from __future__ import annotations

import platform
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import EnvironmentError


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    @mcp.tool(name="lmms_get_status", description="Return actual environment and server status.")
    def lmms_get_status() -> dict:
        settings = ctx.settings
        lmms_path = Path(settings.lmms_executable)
        if not lmms_path.exists():
            raise EnvironmentError(f"LMMS executable not found: {lmms_path}")
        return {
            "server_version": ctx.server_version,
            "python_version": sys.version,
            "platform": platform.platform(),
            "lmms_executable": str(lmms_path),
            "lmms_exists": lmms_path.exists(),
            "working_directory": settings.working_directory,
            "authorized_project_directories": settings.authorized_project_directories,
            "logging_level": settings.logging_level,
            "native_bridge_enabled": settings.native_bridge.enabled,
            "gui_automation_enabled": settings.gui_automation.enabled,
        }