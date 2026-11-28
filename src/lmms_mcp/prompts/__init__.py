"""MCP prompt registration for the LMMS server."""

from __future__ import annotations

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext


def register_prompts(mcp: MCPServer, ctx: ServerContext) -> None:
    @mcp.prompt(name="lmms_analyze_project", description="Analyze an LMMS project using verified capabilities.")
    def analyze_project() -> str:
        return (
            "You are working with the LMMS MCP server. Verified capabilities include reading the feature "
            "registry, loading project XML, inspecting tracks, patterns, notes, instruments, effects, "
            "mixer, and automation. Use lmms_get_capabilities to check current feature status."
        )

    @mcp.prompt(name="lmms_create_music", description="Guide for creating music with currently available LMMS tools.")
    def create_music() -> str:
        return (
            "Use lmms_get_capabilities to determine available features. Verified capabilities include "
            "project creation and editing, note and pattern manipulation, instrument and effect "
            "configuration, automation, and audio rendering via the LMMS CLI."
        )

    @mcp.prompt(name="lmms_edit_music", description="Guide for editing music with currently available LMMS tools.")
    def edit_music() -> str:
        return (
            "Before editing, inspect the feature registry and project XML. Only modify projects in "
            "authorized directories and create backups when required by configuration."
        )

    @mcp.prompt(name="lmms_troubleshoot", description="Troubleshoot LMMS MCP environment issues.")
    def troubleshoot() -> str:
        return (
            "Run lmms_run_diagnostics first. Check the LMMS executable path, authorized directories, "
            "and feature registry. Logs are written to STDERR and must not appear on STDOUT."
        )

    @mcp.prompt(name="lmms_export_project", description="Guide for exporting projects with currently available tools.")
    def export_project() -> str:
        return (
            "Use lmms_get_status and lmms_run_diagnostics to verify the environment. Rendering is "
            "available through the LMMS CLI. Confirm output paths are authorized before writing files."
        )