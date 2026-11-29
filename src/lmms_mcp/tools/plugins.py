"""Plugin, instrument, effect, and preset MCP tools."""

from __future__ import annotations

import os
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


def _source_root(settings) -> Path | None:
    """Locate an LMMS source checkout for parameter-name discovery.

    Users can point at one with ``lmms_source_root`` in the config or the
    ``LMMS_SOURCE_ROOT`` environment variable.  Portable installs are also
    probed next to the executable.  No user-specific hard-coded paths.
    """
    candidates: list[Path] = []
    env = os.environ.get("LMMS_SOURCE_ROOT")
    if env:
        candidates.append(Path(env))
    configured = getattr(settings, "lmms_source_root", None)
    if configured:
        candidates.append(Path(configured))
    root = _lmms_root(settings)
    candidates.extend(
        [
            root / "lmms-source",
            root.parent / "lmms-source",
            root.parent.parent / "lmms-source",
            root.parent.parent.parent / "lmms-source",
            Path.cwd() / "lmms-source",
        ]
    )
    for cand in candidates:
        if cand.exists() and (cand / "plugins").exists():
            return cand.resolve()
    return None


def _lmms_root(settings) -> Path:
    return Path(settings.lmms_executable).resolve().parent


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings

    @mcp.tool(name="lmms_list_instruments", description="Discover installed LMMS instruments.")
    def lmms_list_instruments() -> dict:
        root = _lmms_root(settings)
        return {"instruments": discover_instruments(root, _source_root(settings))}

    @mcp.tool(name="lmms_list_effects", description="Discover installed LMMS effects.")
    def lmms_list_effects() -> dict:
        root = _lmms_root(settings)
        return {"effects": discover_effects(root, _source_root(settings))}

    @mcp.tool(name="lmms_get_instrument_info", description="Get instrument info and discovered parameters.")
    def lmms_get_instrument_info(name: str) -> dict:
        root = _lmms_root(settings)
        for inst in discover_instruments(root, _source_root(settings)):
            if inst["name"] == name.lower():
                return inst
        raise ProjectError(f"Instrument not found: {name}")

    @mcp.tool(name="lmms_add_instrument_track", description="Add an instrument track (alias).")
    def lmms_add_instrument_track(project_path: str, name: str, instrument: str = "tripleoscillator", dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        from ..music import tracks as track_ops
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine):
            track_ops.add_instrument_track(engine, name, instrument)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "name": name, "instrument": instrument}

    @mcp.tool(name="lmms_set_track_instrument", description="Change an existing track's instrument plugin, keeping its notes and clips.")
    def lmms_set_track_instrument(project_path: str, track: Any, instrument: str, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        from lxml import etree

        name = instrument.lower()
        known = {i["name"] for i in discover_instruments(_lmms_root(settings), _source_root(settings))}
        if name not in known:
            raise ProjectError(f"Instrument not installed: {instrument}")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine):
            tr = engine.get_track(track)
            if tr is None:
                raise ProjectError(f"Track not found: {track}")
            it = tr.find("instrumenttrack")
            inst = it.find("instrument") if it is not None else None
            if inst is None:
                raise ProjectError("Track has no instrument")
            for child in list(inst):
                inst.remove(child)
            inst.set("name", name)
            etree.SubElement(inst, name)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "track": track, "instrument": name}

    @mcp.tool(name="lmms_get_instrument_parameters", description="Read instrument parameters from a track.")
    def lmms_get_instrument_parameters(project_path: str, track: Any) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        return get_instrument_parameters(engine, track)

    @mcp.tool(name="lmms_set_instrument_parameters", description="Set instrument parameters on a track.")
    def lmms_set_instrument_parameters(project_path: str, track: Any, params: dict[str, Any], dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        before = {}
        after = {}

        def change(engine):
            nonlocal before, after
            before = get_instrument_parameters(engine, track)
            set_instrument_parameters(engine, track, params)
            after = get_instrument_parameters(engine, track)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {
            "ok": True,
            "dry_run": dry_run,
            "params": params,
            "instrument": after.get("name", before.get("name")),
            "applied": sorted(params),
            "before": before,
            "after": after,
        }

    @mcp.tool(name="lmms_get_effect_parameters", description="List effects and their parameters for a track or project.")
    def lmms_get_effect_parameters(project_path: str, track: Any | None = None) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        effects = effect_engine.list_effects(engine, track) if track is not None else effect_engine.list_effects(engine)
        return {"effects": effects}

    @mcp.tool(name="lmms_add_effect", description="Add an effect to a track.")
    def lmms_add_effect(project_path: str, track: Any, effect_name: str, params: dict[str, Any] | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        added = {}

        def change(engine):
            added.update(effect_engine.add_effect(engine, track, effect_name, params or {}))

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "effect": effect_name, **added}

    @mcp.tool(name="lmms_remove_effect", description="Remove an effect by index from a track.")
    def lmms_remove_effect(project_path: str, track: Any, index: int, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine):
            effect_engine.remove_effect(engine, track, index)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "index": index}

    @mcp.tool(name="lmms_set_effect_parameters", description="Set parameters on an effect by index.")
    def lmms_set_effect_parameters(project_path: str, track: Any, index: int, params: dict[str, Any], dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine):
            effect_engine.set_effect_parameters(engine, track, index, params)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "params": params}

    @mcp.tool(name="lmms_move_effect", description="Move an effect to another position in its chain.")
    def lmms_move_effect(project_path: str, track: Any, index: int, position: int, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        moved = {}

        def change(engine):
            moved.update(effect_engine.move_effect(engine, track, index, position))

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, **moved}

    @mcp.tool(name="lmms_clear_effects", description="Remove all effects from a track or mixer channel (mixer:<name>).")
    def lmms_clear_effects(project_path: str, track: Any, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        removed = 0

        def change(engine):
            nonlocal removed
            removed = effect_engine.clear_effects(engine, track)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "removed": removed}

    @mcp.tool(name="lmms_enable_effects", description="Enable or bypass a whole effect chain.")
    def lmms_enable_effects(project_path: str, track: Any, enabled: bool = True, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine):
            effect_engine.enable_effects(engine, track, enabled)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "enabled": enabled}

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
        settings.require_write()
        settings.require_backup()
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
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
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
        out = settings.require_path(preset_path, "preset output")
        if out.suffix.lower() != ".xpf":
            raise ProjectError(f"Preset output must be a .xpf file: {preset_path}")
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(etree.tostring(root, xml_declaration=True, encoding="UTF-8"))
        return {"ok": True, "preset_path": str(out)}