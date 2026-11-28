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
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            auto_ops.create_automation_pattern(engine, name=name, pos=pos, length=length, points=points or [])

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run}

    @mcp.tool(name="lmms_get_automation_patterns", description="List automation patterns and points.")
    def lmms_get_automation_patterns(project_path: str) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        return {"patterns": auto_ops.get_automation_patterns(engine)}

    def _write(project_path: str, dry_run: bool, change, success: dict[str, Any]) -> dict[str, Any]:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        result: dict[str, Any] = {}

        def apply(engine: ProjectEngine) -> None:
            result.update(change(engine))

        tx.begin()
        tx.add_change(apply)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, **success, **result}

    @mcp.tool(name="lmms_set_automation_pattern", description="Edit automation pattern metadata (name, position, length, mute, controlled object id).")
    def lmms_set_automation_pattern(project_path: str, pattern_index: int, updates: dict[str, Any], dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: auto_ops.set_automation_pattern(engine, pattern_index, updates),
            {"pattern_index": pattern_index},
        )

    @mcp.tool(name="lmms_add_automation_point", description="Add a point to an automation pattern.")
    def lmms_add_automation_point(project_path: str, pattern_index: int, pos: int, value: float, out_value: float | None = None, in_tan: float = 0, out_tan: float = 0, dry_run: bool = False) -> dict:
        extra = {"outValue": value if out_value is None else out_value, "inTan": in_tan, "outTan": out_tan}
        return _write(
            project_path,
            dry_run,
            lambda engine: auto_ops.add_point(engine, pattern_index, pos, value, **extra),
            {"pattern_index": pattern_index},
        )

    @mcp.tool(name="lmms_set_automation_point", description="Edit an automation point by index.")
    def lmms_set_automation_point(project_path: str, pattern_index: int, point_index: int, updates: dict[str, Any], dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: auto_ops.set_point(engine, pattern_index, point_index, updates),
            {"pattern_index": pattern_index, "point_index": point_index},
        )

    @mcp.tool(name="lmms_remove_automation_point", description="Remove an automation point by index.")
    def lmms_remove_automation_point(project_path: str, pattern_index: int, point_index: int, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: {"removed": auto_ops.remove_point(engine, pattern_index, point_index)},
            {"pattern_index": pattern_index, "point_index": point_index},
        )

    @mcp.tool(name="lmms_clear_automation_points", description="Remove all points from an automation pattern.")
    def lmms_clear_automation_points(project_path: str, pattern_index: int, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: {"removed": auto_ops.clear_points(engine, pattern_index)},
            {"pattern_index": pattern_index},
        )

    @mcp.tool(name="lmms_remove_automation_pattern", description="Delete an automation pattern.")
    def lmms_remove_automation_pattern(project_path: str, pattern_index: int, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: {"removed": auto_ops.remove_automation_pattern(engine, pattern_index)},
            {"pattern_index": pattern_index},
        )