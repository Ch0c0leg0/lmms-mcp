"""lmms_run_diagnostics tool."""

from __future__ import annotations

import platform
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    @mcp.tool(name="lmms_run_diagnostics", description="Execute safe diagnostics against the configured environment.")
    def lmms_run_diagnostics() -> dict:
        settings = ctx.settings
        checks: list[dict] = []

        def add(name: str, ok: bool, detail: str) -> None:
            checks.append({"name": name, "ok": ok, "detail": detail})

        lmms_path = Path(settings.lmms_executable)
        add("lmms_executable_exists", lmms_path.exists(), str(lmms_path))

        try:
            settings.resolve_paths()
            add("configuration_valid", True, "Configuration loaded and validated")
        except Exception as exc:  # noqa: BLE001
            add("configuration_valid", False, str(exc))

        registry_ok = bool(ctx.feature_registry.get("features"))
        add("feature_registry_loaded", registry_ok, f"{len(ctx.feature_registry.get('features', []))} features")

        for directory in settings.authorized_project_directories:
            path = Path(directory)
            add(f"authorized_dir:{directory}", path.exists(), "exists" if path.exists() else "missing")

        add("python_version", sys.version_info >= (3, 11), platform.python_version())

        overall = all(check["ok"] for check in checks)
        return {"ok": overall, "checks": checks}