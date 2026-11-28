"""MCP resource registration for the LMMS server."""

from __future__ import annotations

import json

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext


def register_resources(mcp: MCPServer, ctx: ServerContext) -> None:
    @mcp.resource("lmms://status", name="status", mime_type="application/json")
    def status_resource() -> str:
        import platform
        import sys
        from pathlib import Path

        settings = ctx.settings
        return json.dumps(
            {
                "server_version": ctx.server_version,
                "python_version": sys.version,
                "platform": platform.platform(),
                "lmms_executable": settings.lmms_executable,
                "lmms_exists": Path(settings.lmms_executable).exists(),
                "working_directory": settings.working_directory,
            },
            indent=2,
        )

    @mcp.resource("lmms://capabilities", name="capabilities", mime_type="application/json")
    def capabilities_resource() -> str:
        features = ctx.feature_registry.get("features", [])
        return json.dumps(
            {
                "feature_count": len(features),
                "categories": sorted({f.get("category") for f in features if f.get("category")}),
                "by_status": _count_by_status(features),
            },
            indent=2,
        )

    @mcp.resource("lmms://environment", name="environment", mime_type="application/json")
    def environment_resource() -> str:
        from pathlib import Path

        report_path = Path(__file__).resolve().parents[3] / "config" / "environment_report.json"
        if report_path.exists():
            return report_path.read_text(encoding="utf-8")
        return json.dumps({"error": "environment_report.json not found"}, indent=2)

    @mcp.resource("lmms://feature-registry", name="feature-registry", mime_type="application/json")
    def feature_registry_resource() -> str:
        return json.dumps(ctx.feature_registry, indent=2)


def _count_by_status(features: list[dict]) -> dict[str, int]:
    result: dict[str, int] = {}
    for feature in features:
        status = feature.get("status", "UNKNOWN")
        result[status] = result.get(status, 0) + 1
    return result