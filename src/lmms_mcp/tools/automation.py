"""Automation MCP tools."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import LMMSMCPPermissionError as PermissionError, ProjectError
from ..project.engine import ProjectEngine
from ..project.safety import is_file_in_use
from ..project.transactions import ProjectTransaction
from ..music import automation as auto_ops


def _ensure_authorized(settings, path):
    if not settings.is_path_authorized(path):
        raise PermissionError(f"Path not authorized: {path}")


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings

    @mcp.tool(name="lmms_create_automation_pattern", description="Create an automation pattern with optional points.")
    def lmms_create_automation_pattern(project_path: str, name: str = "", pos: int = 0, length: int = 192, points: list[dict[str, Any]] | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            auto_ops.create_automation_pattern(engine, name=name, pos=pos, length=length, points=points or [])

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run}

    @mcp.tool(name="lmms_get_automation_patterns", description="List automation patterns and points.")
    def lmms_get_automation_patterns(project_path: str) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        return {"patterns": auto_ops.get_automation_patterns(engine)}