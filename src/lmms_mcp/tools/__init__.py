"""MCP tool registration for the LMMS server."""

from __future__ import annotations

import functools
import json
from typing import Any, Callable

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent

from ..core.context import ServerContext
from ..core.errors import LMMSError


def _guard_lmms_errors(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Return LMMS domain errors as protocol errors with their message intact.

    The MCP SDK wraps unexpected exceptions into ``Error executing tool ...``,
    which hides the reason from the client. Tool-originated failures are part
    of the protocol, so convert them here before the SDK sees them.
    """

    @functools.wraps(fn)
    def guarded(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except LMMSError as exc:
            payload = exc.to_dict()
            text = json.dumps(payload, ensure_ascii=False)
            return CallToolResult(
                content=[TextContent(type="text", text=text)],
                structured_content=payload,
                is_error=True,
            )

    return guarded


def register_tools(mcp: MCPServer, ctx: ServerContext) -> None:
    from . import status, capabilities, diagnostics, server_info, project, music, plugins, gui, bridge, audio, inspection, automation, mixer, samples, controllers

    original_add_tool = mcp.add_tool

    def add_tool(fn: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
        return original_add_tool(_guard_lmms_errors(fn), *args, **kwargs)

    mcp.add_tool = add_tool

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
    mixer.register(mcp, ctx)
    samples.register(mcp, ctx)
    controllers.register(mcp, ctx)