"""MCP server construction for LMMS control."""

from __future__ import annotations

from pathlib import Path

from mcp.server.mcpserver import MCPServer

from .core.context import ServerContext
from .core.logging import get_logger, setup_logging
from .settings import load_settings
from .tools import register_tools
from .resources import register_resources
from .prompts import register_prompts

logger = get_logger("server")


def create_server(config_path: str | None = None) -> MCPServer:
    settings = load_settings(config_path)
    setup_logging(settings.logging_level, "lmms_mcp")
    logger.info("Loaded configuration; LMMS executable=%s", settings.lmms_executable)

    ctx = ServerContext(settings=settings, server_version="1.2.7", config_path=config_path)
    try:
        ctx.load_feature_registry()
        logger.info("Loaded %d features", len(ctx.feature_registry.get("features", [])))
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to load feature registry: %s", exc)

    mcp = MCPServer(
        name="lmms-opencode-mcp",
        instructions=(
            "MCP server for LMMS project composition, instruments, effects, automation, rendering, "
            "audio analysis, GUI automation and diagnostics. Prefer project-file tools; GUI control "
            "is best-effort because LMMS 1.2.2 widgets are not exposed via UI Automation."
        ),
    )

    register_tools(mcp, ctx)
    register_resources(mcp, ctx)
    register_prompts(mcp, ctx)

    logger.info("MCP server initialized")
    return mcp