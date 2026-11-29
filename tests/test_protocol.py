import sys
from pathlib import Path

import pytest
from mcp.client.stdio import stdio_client, StdioServerParameters

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"


@pytest.mark.asyncio
async def test_protocol_level():
    params = StdioServerParameters(
        command=str(ROOT / ".venv" / "Scripts" / "python.exe"),
        args=["-m", "lmms_mcp", "--config", str(ROOT / "config" / "default.json")],
        env={"PYTHONPATH": str(SRC)},
    )
    async with stdio_client(params) as (read, write):
        from mcp.client.session import ClientSession

        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            tool_names = {t.name for t in tools.tools}
            assert "lmms_get_status" in tool_names
            assert "lmms_get_capabilities" in tool_names
            assert "lmms_run_diagnostics" in tool_names
            assert "lmms_get_server_info" in tool_names
            assert "lmms_list_projects" in tool_names
            assert "lmms_inspect_project" in tool_names
            assert "lmms_set_project_settings" in tool_names
            assert "lmms_rename_track" in tool_names
            assert "lmms_undo_last_change" in tool_names
            assert "lmms_create_pattern" in tool_names
            assert "lmms_add_notes" in tool_names
            assert "lmms_pitch_to_midi" in tool_names
            assert "lmms_timing_convert" in tool_names
            assert "lmms_list_instruments" in tool_names
            assert "lmms_list_effects" in tool_names
            assert "lmms_get_presets" in tool_names
            assert "lmms_analyze_audio" in tool_names

            resources = await session.list_resources()
            uris = {str(r.uri) for r in resources.resources}
            assert "lmms://status" in uris
            assert "lmms://capabilities" in uris
            assert "lmms://environment" in uris
            assert "lmms://feature-registry" in uris

            prompts = await session.list_prompts()
            prompt_names = {p.name for p in prompts.prompts}
            assert "lmms_analyze_project" in prompt_names
            assert "lmms_create_music" in prompt_names
            assert "lmms_edit_music" in prompt_names
            assert "lmms_troubleshoot" in prompt_names
            assert "lmms_export_project" in prompt_names

            result = await session.call_tool("lmms_get_status", {})
            assert result.content
            diag = await session.call_tool("lmms_run_diagnostics", {})
            assert diag.content