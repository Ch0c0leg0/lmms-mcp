"""Plugin, instrument, effect, and preset MCP tools."""

from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import LMMSMCPPermissionError as PermissionError, ProjectError
from ..project.engine import ProjectEngine
from ..project.safety import is_file_in_use
from ..project.transactions import ProjectTransaction
from ..instruments.registry import discover_instruments
from ..effects.registry import discover_effects
from ..instruments.parameters import get_instrument_parameters, set_instrument_parameters
from ..effects import engine as effect_engine


def _ensure_authorized(settings, path):
    if not settings.is_path_authorized(path):
        raise PermissionError(f"Path not authorized: {path}")


def _source_root() -> Path | None:
    for cand in (Path(r"C:\Users\Ch0c0leg0\Documents\LMMS-Tout\lmms-source"), Path(r"C:\Users\Ch0c0leg0\Documents\lmms-source")):
        if cand.exists():
            return cand
    return None


def _lmms_root(settings) -> Path:
    return Path(settings.lmms_executable).resolve().parent


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings

    @mcp.tool(name="lmms_list_instruments", description="Discover installed LMMS instruments.")
    def lmms_list_instruments() -> dict:
        root = _lmms_root(settings)
        return {"instruments": discover_instruments(root, _source_root())}

    @mcp.tool(name="lmms_list_effects", description="Discover installed LMMS effects.")
    def lmms_list_effects() -> dict:
        root = _lmms_root(settings)
        return {"effects": discover_effects(root, _source_root())}

    @mcp.tool(name="lmms_get_instrument_info", description="Get instrument info and discovered parameters.")
    def lmms_get_instrument_info(name: str) -> dict:
        root = _lmms_root(settings)
        for inst in discover_instruments(root, _source_root()):
            if inst["name"] == name.lower():
                return inst
        raise ProjectError(f"Instrument not found: {name}")

    @mcp.tool(name="lmms_add_instrument_track", description="Add an instrument track (alias).")
    def lmms_add_instrument_track(project_path: str, name: str, instrument: str = "tripleoscillator", dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        from ..music import tracks as track_ops
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine):
            track_ops.add_instrument_track(engine, name, instrument)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "name": name, "instrument": instrument}

    @mcp.tool(name="lmms_get_instrument_parameters", description="Read instrument parameters from a track.")
    def lmms_get_instrument_parameters(project_path: str, track: Any) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        return get_instrument_parameters(engine, track)

    @mcp.tool(name="lmms_set_instrument_parameters", description="Set instrument parameters on a track.")
    def lmms_set_instrument_parameters(project_path: str, track: Any, params: dict[str, Any], dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine):
            set_instrument_parameters(engine, track, params)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "params": params}

    @mcp.tool(name="lmms_get_effect_parameters", description="List effects and their parameters for a track or project.")
    def lmms_get_effect_parameters(project_path: str, track: Any | None = None) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        effects = effect_engine.list_effects(engine, track) if track is not None else effect_engine.list_effects(engine)
        return {"effects": effects}

    @mcp.tool(name="lmms_add_effect", description="Add an effect to a track.")
    def lmms_add_effect(project_path: str, track: Any, effect_name: str, params: dict[str, Any] | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine):
            effect_engine.add_effect(engine, track, effect_name, params or {})

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "effect": effect_name}

    @mcp.tool(name="lmms_remove_effect", description="Remove an effect by index from a track.")
    def lmms_remove_effect(project_path: str, track: Any, index: int, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine):
            effect_engine.remove_effect(engine, track, index)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "index": index}

    @mcp.tool(name="lmms_set_effect_parameters", description="Set parameters on an effect by index.")
    def lmms_set_effect_parameters(project_path: str, track: Any, index: int, params: dict[str, Any], dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine):
            effect_engine.set_effect_parameters(engine, track, index, params)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "params": params}

    def _preset_dirs() -> list[Path]:
        dirs = []
        root = _lmms_root(settings)
        dirs.append(root / "data" / "presets")
        user = Path(settings.working_directory) / "presets"
        if user.exists():
            dirs.append(user)
        return dirs

    @mcp.tool(name="lmms_get_presets", description="List available preset files.")
    def lmms_get_presets(instrument: str | None = None) -> dict:
        presets = []
        for d in _preset_dirs():
            if not d.exists():
                continue
            for f in d.rglob("*.xpf"):
                if instrument and instrument.lower() not in str(f).lower():
                    continue
                presets.append(str(f))
        return {"presets": presets, "count": len(presets)}

    @mcp.tool(name="lmms_load_preset", description="Load a preset onto a track's instrument.")
    def lmms_load_preset(project_path: str, track: Any, preset_path: str, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        # Presets may live in the LMMS installation directory, which is not
        # necessarily an authorized project directory. Allow preset paths that
        # are under the LMMS root as well.
        preset_p = Path(preset_path)
        if not settings.is_path_authorized(preset_p):
            try:
                preset_p.resolve().relative_to(_lmms_root(settings))
            except ValueError:
                raise PermissionError(f"Path not authorized: {preset_path}")
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        from lxml import etree

        preset_file = Path(preset_path)
        if not preset_file.exists():
            raise ProjectError(f"Preset file not found: {preset_path}")
        preset_xml = preset_file.read_bytes()
        root = etree.fromstring(preset_xml)
        # find instrumenttrack element
        it_preset = root.find(".//instrumenttrack")
        if it_preset is None:
            raise ProjectError("Preset does not contain an instrumenttrack")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine):
            tr = engine.get_track(track)
            if tr is None:
                raise ProjectError("Track not found")
            # remove existing instrumenttrack
            for old in tr.findall("instrumenttrack"):
                tr.remove(old)
            tr.append(etree.fromstring(etree.tostring(it_preset)))

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "preset": preset_path}

    @mcp.tool(name="lmms_save_preset", description="Save a track's instrument as a preset file.")
    def lmms_save_preset(project_path: str, track: Any, preset_path: str) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        tr = engine.get_track(track)
        if tr is None:
            raise ProjectError("Track not found")
        it = tr.find("instrumenttrack")
        if it is None:
            raise ProjectError("Track has no instrument")
        from lxml import etree

        root = etree.Element("multimediaproject", {"version": "1.0", "creator": "LMMS", "creatorversion": "1.2.2", "type": "instrumenttracksettings"})
        etree.SubElement(root, "head")
        container = etree.SubElement(root, "instrumenttracksettings")
        container.append(etree.fromstring(etree.tostring(it)))
        Path(preset_path).parent.mkdir(parents=True, exist_ok=True)
        Path(preset_path).write_bytes(etree.tostring(root, xml_declaration=True, encoding="UTF-8"))
        return {"ok": True, "preset_path": preset_path}