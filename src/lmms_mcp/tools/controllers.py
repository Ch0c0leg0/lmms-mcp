"""Controller rack MCP tools."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import ProjectError
from ..music import controllers as controller_ops
from ..project.engine import ProjectEngine
from ..project.safety import is_file_in_use
from ..project.transactions import ProjectTransaction


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings

    def _write(project_path: str, dry_run: bool, change: Callable[[ProjectEngine], Any], success: dict[str, Any]) -> dict[str, Any]:
        resolved = settings.require_path(project_path, "project")
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(resolved):
            raise ProjectError("Project file in use by another process; refusing to modify")
        tx = ProjectTransaction(source_path=resolved, backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        result: dict[str, Any] = {}

        def apply(engine: ProjectEngine) -> None:
            result.update(change(engine))

        tx.begin()
        tx.add_change(apply)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, **success, **result}

    @mcp.tool(name="lmms_list_controllers", description="List LFO/MIDI/Peak controllers in a project.")
    def lmms_list_controllers(project_path: str) -> dict:
        settings.require_path(project_path, "project")
        return {"controllers": controller_ops.list_controllers(ProjectEngine.load(project_path))}

    @mcp.tool(name="lmms_list_controllable_ids", description="List automatable parameter ids available for controller connections.")
    def lmms_list_controllable_ids(project_path: str) -> dict:
        settings.require_path(project_path, "project")
        return {"parameters": controller_ops.list_controllable_ids(ProjectEngine.load(project_path))}

    @mcp.tool(name="lmms_add_controller", description="Add an LFO, MIDI or Peak controller.")
    def lmms_add_controller(project_path: str, kind: str = "lfo", name: str | None = None, params: dict[str, Any] | None = None, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: controller_ops.add_controller(engine, kind, name=name, params=params),
            {"kind": kind},
        )

    @mcp.tool(name="lmms_set_controller", description="Set controller attributes by name or index.")
    def lmms_set_controller(project_path: str, controller: Any, updates: dict[str, Any], dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: controller_ops.set_controller(engine, controller, updates),
            {"controller": controller},
        )

    @mcp.tool(name="lmms_remove_controller", description="Remove a controller by name or index.")
    def lmms_remove_controller(project_path: str, controller: Any, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: {"removed": controller_ops.remove_controller(engine, controller)},
            {"controller": controller},
        )

    @mcp.tool(name="lmms_connect_controller", description="Connect a controller to a parameter id or locator from lmms_list_controllable_ids.")
    def lmms_connect_controller(project_path: str, controller: Any, target_id: int | str, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: controller_ops.connect_controller(engine, controller, target_id),
            {"controller": controller, "target_id": target_id},
        )

    @mcp.tool(name="lmms_disconnect_controller", description="Remove controller connections from a parameter id or locator.")
    def lmms_disconnect_controller(project_path: str, target_id: int | str, controller: Any | None = None, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: {"removed": controller_ops.disconnect_controller(engine, target_id, controller)},
            {"target_id": target_id},
        )
