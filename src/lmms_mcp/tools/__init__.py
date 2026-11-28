"""MCP tool registration for the LMMS server."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext


def register_tools(mcp: MCPServer, ctx: ServerContext) -> None:
    from . import status, capabilities, diagnostics, server_info, project, music, plugins, gui, bridge, audio, inspection, automation

    status.register(mcp, ctx)
    capabilities.register(mcp, ctx)
    diagnostics.register(mcp, ctx)
    server_info.register(mcp, ctx)
    project.register(mcp, ctx)
    music.register(mcp, ctx)
    plugins.register(mcp, ctx)
    gui.register(mcp, ctx)
    bridge.register(mcp, ctx)
    audio.register(mcp, ctx)
    inspection.register(mcp, ctx)
    automation.register(mcp, ctx)