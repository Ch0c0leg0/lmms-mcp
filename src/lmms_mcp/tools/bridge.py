"""Native bridge MCP tools."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import BridgeError
from ..bridge import client as bridge_client

_client = None


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings

    @mcp.tool(name="lmms_bridge_status", description="Report native bridge availability.")
    def lmms_bridge_status() -> dict:
        connected = _client is not None and _client.handle is not None
        endpoint = settings.native_bridge.endpoint or bridge_client.PIPE_NAME
        available = connected or bridge_client.pipe_exists(endpoint)
        return {
            "enabled_in_config": settings.native_bridge.enabled,
            "endpoint": endpoint,
            "client_connected": connected,
            "available": available,
            "reason": None if available else "Native bridge component is not built/installed in this environment.",
        }

    @mcp.tool(name="lmms_bridge_connect", description="Attempt to connect to the native bridge.")
    def lmms_bridge_connect() -> dict:
        global _client
        if not settings.native_bridge.enabled:
            return {"connected": False, "reason": "Native bridge disabled in configuration."}
        _client = bridge_client.BridgeClient(settings.native_bridge.endpoint or bridge_client.PIPE_NAME)
        try:
            _client.connect()
            return {"connected": True}
        except Exception as exc:
            _client = None
            return {"connected": False, "reason": str(exc)}

    @mcp.tool(name="lmms_bridge_disconnect", description="Disconnect from the native bridge.")
    def lmms_bridge_disconnect() -> dict:
        global _client
        if _client is not None:
            _client.close()
            _client = None
        return {"disconnected": True}

    @mcp.tool(name="lmms_bridge_call", description="Call a native bridge operation (requires connected bridge).")
    def lmms_bridge_call(operation: str, target: str | None = None, params: dict | None = None, timeout_ms: int = 5000) -> dict:
        global _client
        if _client is None or _client.handle is None:
            raise BridgeError("Bridge is not connected")
        return _client.call(operation, target=target, params=params or {}, timeout_ms=timeout_ms)