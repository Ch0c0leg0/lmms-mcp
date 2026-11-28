"""lmms_get_capabilities tool."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    @mcp.tool(name="lmms_get_capabilities", description="Read the feature registry and report available capabilities.")
    def lmms_get_capabilities() -> dict:
        registry = ctx.feature_registry or {}
        features = registry.get("features", [])
        by_status: dict[str, int] = {}
        for feature in features:
            status = feature.get("status", "UNKNOWN")
            by_status[status] = by_status.get(status, 0) + 1
        return {
            "lmms_version": registry.get("lmms_version"),
            "phase": registry.get("phase"),
            "feature_count": len(features),
            "by_status": by_status,
            "categories": sorted({f.get("category") for f in features if f.get("category")}),
        }