"""Project inspection MCP tools."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import LMMSMCPPermissionError as PermissionError, ProjectError
from ..project.engine import ProjectEngine
from ..project.safety import is_file_in_use


def _ensure_authorized(settings, path):
    if not settings.is_path_authorized(path):
        raise PermissionError(f"Path not authorized: {path}")


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings

    @mcp.tool(name="lmms_get_mixer_channels", description="List mixer channels in a project.")
    def lmms_get_mixer_channels(project_path: str) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        return {"channels": engine.mixer_channels()}

    @mcp.tool(name="lmms_get_automation", description="Get automation data from a project.")
    def lmms_get_automation(project_path: str) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        return {"automation": engine.automation()}

    @mcp.tool(name="lmms_get_sample_references", description="List sample references in a project.")
    def lmms_get_sample_references(project_path: str) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        return {"samples": engine.sample_references()}

    @mcp.tool(name="lmms_get_controllers", description="Get controller data from a project.")
    def lmms_get_controllers(project_path: str) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        return {"controllers": engine.controllers()}

    @mcp.tool(name="lmms_validate_project", description="Validate a project by parsing and LMMS dump.")
    def lmms_validate_project(project_path: str) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        # run lmms dump
        proc = subprocess.run([settings.lmms_executable, "dump", project_path], capture_output=True, text=True, timeout=120)
        return {
            "xml_parse_ok": True,
            "lmms_dump_returncode": proc.returncode,
            "lmms_dump_stderr": proc.stderr,
            "track_count": len(engine.list_tracks(include_nested=True)),
        }