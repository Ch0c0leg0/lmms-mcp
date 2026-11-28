"""lmms_get_server_info tool."""

from __future__ import annotations

import sys

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    @mcp.tool(name="lmms_get_server_info", description="Return server version, Python version, protocol status, and configuration.")
    def lmms_get_server_info() -> dict:
        return {
            "server_name": "lmms-opencode-mcp",
            "server_version": ctx.server_version,
            "python_version": sys.version,
            "protocol": "MCP over STDIO",
            "configuration_path": ctx.config_path,
            "features_registered": len(ctx.feature_registry.get("features", [])),
        }