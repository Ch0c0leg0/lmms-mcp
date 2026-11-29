"""MCP resource registration for the LMMS server."""

from __future__ import annotations

import json

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext


def register_resources(mcp: MCPServer, ctx: ServerContext) -> None:
    @mcp.resource("lmms://status", name="status", mime_type="application/json")
    def status_resource() -> str:
        import platform
        import sys
        from pathlib import Path

        settings = ctx.settings
        return json.dumps(
            {
                "server_version": ctx.server_version,
                "python_version": sys.version,
                "platform": platform.platform(),
                "lmms_executable": settings.lmms_executable,
                "lmms_exists": Path(settings.lmms_executable).exists(),
                "working_directory": settings.working_directory,
            },
            indent=2,
        )

    @mcp.resource("lmms://capabilities", name="capabilities", mime_type="application/json")
    def capabilities_resource() -> str:
        features = ctx.feature_registry.get("features", [])
        return json.dumps(
            {
                "feature_count": len(features),
                "categories": sorted({f.get("category") for f in features if f.get("category")}),
                "by_status": _count_by_status(features),
            },
            indent=2,
        )

    @mcp.resource("lmms://environment", name="environment", mime_type="application/json")
    def environment_resource() -> str:
        """Generate a live, machine-agnostic environment report.

        The previous static ``config/environment_report.json`` contained stale
        host/session details, so the resource now derives its data at read time.
        """
        import os
        import platform
        import shutil
        import sys
        from pathlib import Path

        settings = ctx.settings

        def _is_admin() -> bool:
            try:
                import ctypes

                return bool(ctypes.windll.shell32.IsUserAnAdmin())
            except Exception:  # noqa: BLE001 - non-Windows or restricted context
                return False

        toolchain = {
            name: shutil.which(name) for name in ("cl", "g++", "cmake", "qmake", "mingw32-make")
        }
        return json.dumps(
            {
                "platform": platform.platform(),
                "python_version": sys.version,
                "executable": sys.executable,
                "admin_rights": _is_admin(),
                "toolchain": toolchain,
                "lmms_executable": settings.lmms_executable,
                "lmms_exists": Path(settings.lmms_executable).exists(),
                "authorized_project_directories": settings.authorized_project_directories,
                "backup_directory": settings.backup_directory,
                "default_export_directory": settings.default_export_directory,
                "gui_automation_enabled": settings.gui_automation.enabled,
                "native_bridge_enabled": settings.native_bridge.enabled,
                "allow_gui_automation": settings.safety.allow_gui_automation,
                "allow_write": settings.safety.allow_write,
                "allow_render": settings.safety.allow_render,
                "config_path": str(ctx.config_path) if ctx.config_path else None,
                "environment_variables": {
                    key: os.environ.get(key)
                    for key in ("LMMS_SOURCE_ROOT", "PYTHONPATH")
                },
            },
            indent=2,
        )

    @mcp.resource("lmms://feature-registry", name="feature-registry", mime_type="application/json")
    def feature_registry_resource() -> str:
        return json.dumps(ctx.feature_registry, indent=2)


def _count_by_status(features: list[dict]) -> dict[str, int]:
    result: dict[str, int] = {}
    for feature in features:
        status = feature.get("status", "UNKNOWN")
        result[status] = result.get(status, 0) + 1
    return result