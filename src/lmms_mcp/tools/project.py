"""Project-engine MCP tools."""

from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import LMMSMCPPermissionError as PermissionError, ProjectError, ValidationError
from ..project.engine import ProjectEngine
from ..project.safety import is_file_in_use, is_lmms_running
from ..project.transactions import ProjectTransaction


def _authorized(settings, path: str | Path) -> bool:
    return settings.is_path_authorized(path)


def _ensure_authorized(settings, path: str | Path) -> None:
    if not _authorized(settings, path):
        raise PermissionError(f"Path is not in an authorized project directory: {path}")


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings

    @mcp.tool(name="lmms_list_projects", description="List LMMS projects in authorized directories.")
    def lmms_list_projects(directory: str | None = None) -> dict:
        dirs = [directory] if directory else settings.authorized_project_directories
        for d in dirs:
            _ensure_authorized(settings, d)
        projects = []
        for d in dirs:
            p = Path(d)
            if not p.exists():
                continue
            for ext in ("*.mmp", "*.mmpz"):
                for f in p.rglob(ext):
                    projects.append({"path": str(f), "name": f.name, "size": f.stat().st_size})
        return {"projects": projects, "count": len(projects)}

    @mcp.tool(name="lmms_inspect_project", description="Inspect an LMMS project file.")
    def lmms_inspect_project(project_path: str) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            return {"warning": "Project file appears to be open in another process", "path": project_path}
        engine = ProjectEngine.load(project_path)
        return {
            "metadata": engine.metadata(),
            "master_settings": engine.master_settings(),
            "track_count": len(engine.list_tracks(include_nested=True)),
            "pattern_count": len(engine.list_patterns()),
            "sample_references": engine.sample_references(),
            "lmms_running": is_lmms_running(),
        }

    @mcp.tool(name="lmms_get_project_overview", description="Get a concise overview of an LMMS project.")
    def lmms_get_project_overview(project_path: str) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        return {
            "path": str(engine.path),
            "format": str(engine.format.value),
            "tempo": engine.tempo(),
            "time_signature": engine.time_signature(),
            "master_volume": engine.master_settings().get("mastervol"),
            "track_count": len(engine.list_tracks()),
            "nested_track_count": len(engine.list_tracks(include_nested=True)),
            "pattern_count": len(engine.list_patterns()),
        }

    @mcp.tool(name="lmms_list_tracks", description="List tracks in an LMMS project.")
    def lmms_list_tracks(project_path: str, include_nested: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        return {"tracks": engine.list_tracks(include_nested=include_nested)}

    @mcp.tool(name="lmms_get_track_details", description="Get details for a track by index or name.")
    def lmms_get_track_details(project_path: str, track: Any) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        details = engine.get_track_details(track)
        if details is None:
            raise ProjectError(f"Track not found: {track}")
        return details

    @mcp.tool(name="lmms_copy_project", description="Copy an LMMS project to a new path.")
    def lmms_copy_project(source_path: str, destination_path: str) -> dict:
        _ensure_authorized(settings, source_path)
        _ensure_authorized(settings, destination_path)
        engine = ProjectEngine.load(source_path)
        dest = engine.copy_project(destination_path)
        return {"source": source_path, "destination": str(dest)}

    @mcp.tool(name="lmms_set_project_settings", description="Set supported project settings (tempo, time signature, master values).")
    def lmms_set_project_settings(
        project_path: str,
        bpm: str | None = None,
        timesig_numerator: str | None = None,
        timesig_denominator: str | None = None,
        mastervol: str | None = None,
        masterpitch: str | None = None,
        dry_run: bool = False,
    ) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file is in use by another process; refusing to modify")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            engine.set_project_settings(
                bpm=bpm,
                timesig_numerator=timesig_numerator,
                timesig_denominator=timesig_denominator,
                mastervol=mastervol,
                masterpitch=masterpitch,
            )

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        if dry_run:
            return {"ok": True, "dry_run": True}
        return {"ok": True, "dry_run": False, "settings": ProjectEngine.load(project_path).master_settings()}

    @mcp.tool(name="lmms_rename_track", description="Rename a track by index or name.")
    def lmms_rename_track(project_path: str, track: Any, new_name: str, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file is in use by another process; refusing to modify")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            engine.rename_track(track, new_name)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "new_name": new_name}

    @mcp.tool(name="lmms_apply_project_changes", description="Apply a list of supported project changes transactionally.")
    def lmms_apply_project_changes(project_path: str, changes: list[dict[str, Any]], dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file is in use by another process; refusing to modify")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            for item in changes:
                kind = item.get("type")
                if kind == "set_project_settings":
                    allowed = {
                        "bpm",
                        "timesig_numerator",
                        "timesig_denominator",
                        "mastervol",
                        "masterpitch",
                    }
                    unknown = set(item) - {"type"} - allowed
                    if unknown:
                        raise ValidationError(f"Unsupported project settings: {sorted(unknown)}")
                    engine.set_project_settings(**{k: v for k, v in item.items() if k != "type"})
                elif kind == "rename_track":
                    engine.rename_track(item["track"], item["new_name"])
                elif kind == "set_track_settings":
                    from ..music.tracks import set_track_settings

                    allowed = {"name", "muted", "solo", "vol", "pan", "pitch"}
                    unknown = set(item) - {"type", "track"} - allowed
                    if unknown:
                        raise ValidationError(f"Unsupported track settings: {sorted(unknown)}")
                    set_track_settings(
                        engine,
                        item["track"],
                        **{k: v for k, v in item.items() if k in allowed},
                    )
                elif kind == "set_track_instrument":
                    from lxml import etree

                    track = engine.get_track(item["track"])
                    if track is None:
                        raise ValidationError(f"Track not found: {item['track']}")
                    instrument_track = track.find("instrumenttrack")
                    instrument = instrument_track.find("instrument") if instrument_track is not None else None
                    if instrument is None:
                        raise ValidationError(f"Track has no instrument: {item['track']}")
                    new_name = str(item["instrument"]).lower()
                    for child in list(instrument):
                        instrument.remove(child)
                    instrument.set("name", new_name)
                    etree.SubElement(instrument, new_name)
                elif kind == "set_instrument_parameters":
                    from ..instruments.parameters import set_instrument_parameters

                    set_instrument_parameters(engine, item["track"], item["params"])
                elif kind == "set_effect_parameters":
                    from ..effects.engine import set_effect_parameters

                    set_effect_parameters(engine, item["track"], item["index"], item["params"])
                elif kind == "set_plugin_raw_xml":
                    # Escape hatch for plugins whose internal structure is opaque
                    # (VST/LV2 blobs, ZynAddSubFX, SF2, ...). The XML is written
                    # verbatim inside the instrument or effect element.
                    from lxml import etree

                    from ..effects.engine import _resolve_target

                    plugin = str(item.get("plugin", "instrument")).lower()
                    payload = str(item["xml"])
                    try:
                        wrapper = etree.fromstring(f"<_root>{payload}</_root>")
                    except etree.XMLSyntaxError as exc:
                        raise ValidationError(f"Invalid plugin XML: {exc}") from exc
                    children = list(wrapper)
                    attrs = dict(wrapper.attrib)
                    if plugin == "instrument":
                        track = engine.get_track(item["track"])
                        if track is None:
                            raise ValidationError(f"Track not found: {item['track']}")
                        instrument_track = track.find("instrumenttrack")
                        container = instrument_track.find("instrument") if instrument_track is not None else None
                        if container is None:
                            raise ValidationError(f"Track has no instrument: {item['track']}")
                    elif plugin == "effect":
                        target = _resolve_target(engine, item["track"])
                        fx = target["fxchain"]
                        effects = fx.findall("effect") if fx is not None else []
                        index = int(item.get("index", 0))
                        if index < 0 or index >= len(effects):
                            raise ValidationError(f"Effect index out of range: {index}")
                        container = effects[index]
                    else:
                        raise ValidationError("plugin must be 'instrument' or 'effect'")
                    for child in list(container):
                        container.remove(child)
                    for key in list(container.attrib):
                        del container.attrib[key]
                    container.attrib.update(attrs)
                    for child in children:
                        container.append(child)
                elif kind == "add_notes":
                    from ..music.notes import add_notes

                    add_notes(engine, item["track"], item.get("pattern_index", 0), item["notes"])
                elif kind == "set_pattern_properties":
                    from ..music.notes import set_pattern_properties

                    allowed = {"name", "steps", "pos", "position_ticks", "muted"}
                    unknown = set(item) - {"type", "track", "pattern_index"} - allowed
                    if unknown:
                        raise ValidationError(f"Unsupported pattern properties: {sorted(unknown)}")
                    values = {k: v for k, v in item.items() if k in allowed}
                    if "pos" in values:
                        values["position_ticks"] = values.pop("pos")
                    set_pattern_properties(
                        engine,
                        item["track"],
                        item.get("pattern_index", 0),
                        **values,
                    )
                else:
                    raise ValidationError(f"Unsupported change type: {kind}")

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "change_count": len(changes)}

    @mcp.tool(name="lmms_undo_last_change", description="Undo the most recent project change (up to 50 levels).")
    def lmms_undo_last_change() -> dict:
        if not ctx.undo_stack:
            raise ProjectError("No project change to undo")
        target, backup = ctx.undo_stack.pop()
        backup_path = Path(backup)
        target_path = Path(target)
        if not backup_path.exists():
            raise ProjectError(f"Backup not found: {backup}")
        _ensure_authorized(settings, target_path)
        if is_file_in_use(target_path):
            raise ProjectError("Project file is in use by another process; refusing to undo")
        shutil.copy2(backup_path, target_path)
        if ctx.undo_stack:
            ctx.last_project_path, ctx.last_project_backup = ctx.undo_stack[-1]
        else:
            ctx.last_project_path = ctx.last_project_backup = None
        return {
            "ok": True,
            "restored": str(target_path),
            "from_backup": str(backup_path),
            "remaining_undo_levels": len(ctx.undo_stack),
        }