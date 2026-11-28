"""FX mixer management MCP tools."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import ProjectError
from ..mixer import engine as mixer_engine
from ..project.engine import ProjectEngine
from ..project.safety import is_file_in_use
from ..project.transactions import ProjectTransaction


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings

    def _write(project_path: str, dry_run: bool, change: Callable[[ProjectEngine], Any], success: dict[str, Any]) -> dict[str, Any]:
        settings.require_path(project_path, "project")
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use by another process; refusing to modify")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        result: dict[str, Any] = {}

        def apply(engine: ProjectEngine) -> None:
            result.update(change(engine))

        tx.begin()
        tx.add_change(apply)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, **success, **result}

    @mcp.tool(name="lmms_list_mixer_channels", description="List FX mixer channels, volume, mute/solo, sends and effect counts.")
    def lmms_list_mixer_channels(project_path: str) -> dict:
        settings.require_path(project_path, "project")
        engine = ProjectEngine.load(project_path)
        return {"channels": mixer_engine.list_channels(engine)}

    @mcp.tool(name="lmms_add_mixer_channel", description="Add an FX mixer channel.")
    def lmms_add_mixer_channel(project_path: str, name: str, volume: float = 1.0, muted: bool = False, soloed: bool = False, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: mixer_engine.add_channel(engine, name, volume=volume, muted=muted, soloed=soloed),
            {"name": name},
        )

    @mcp.tool(name="lmms_set_mixer_channel", description="Change an FX channel's name, volume, mute or solo state.")
    def lmms_set_mixer_channel(project_path: str, channel: Any, name: str | None = None, volume: float | None = None, muted: bool | None = None, soloed: bool | None = None, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: mixer_engine.set_channel(engine, channel, name=name, volume=volume, muted=muted, soloed=soloed),
            {"channel": channel},
        )

    @mcp.tool(name="lmms_remove_mixer_channel", description="Remove an FX channel and update routing (Master cannot be removed).")
    def lmms_remove_mixer_channel(project_path: str, channel: Any, dry_run: bool = False) -> dict:
        return _write(project_path, dry_run, lambda engine: mixer_engine.remove_channel(engine, channel), {"channel": channel})

    @mcp.tool(name="lmms_set_mixer_send", description="Create or update a send from one FX channel to another.")
    def lmms_set_mixer_send(project_path: str, channel: Any, destination: Any, amount: float, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: mixer_engine.set_send(engine, channel, destination, amount),
            {"channel": channel, "destination": destination},
        )

    @mcp.tool(name="lmms_remove_mixer_send", description="Remove a send between FX channels.")
    def lmms_remove_mixer_send(project_path: str, channel: Any, destination: Any, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: {"removed": mixer_engine.remove_send(engine, channel, destination)},
            {"channel": channel, "destination": destination},
        )

    @mcp.tool(name="lmms_route_track_to_channel", description="Route an instrument or sample track to an FX mixer channel.")
    def lmms_route_track_to_channel(project_path: str, track: Any, channel: Any, dry_run: bool = False) -> dict:
        return _write(
            project_path,
            dry_run,
            lambda engine: mixer_engine.route_track(engine, track, channel),
            {"track": track, "channel": channel},
        )

    @mcp.tool(name="lmms_get_track_routing", description="List track to FX channel routing.")
    def lmms_get_track_routing(project_path: str) -> dict:
        settings.require_path(project_path, "project")
        engine = ProjectEngine.load(project_path)
        return {"routing": mixer_engine.list_routing(engine)}
