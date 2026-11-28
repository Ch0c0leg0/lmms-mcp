"""Musical engine MCP tools."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

from ..core.context import ServerContext
from ..core.errors import LMMSMCPPermissionError as PermissionError, ProjectError, ValidationError
from ..project.engine import ProjectEngine
from ..project.safety import is_file_in_use
from ..project.transactions import ProjectTransaction
from ..music import notes as note_ops
from ..music import pitch
from ..music import timing
from ..music import tracks as track_ops
from ..music import arrangement


def _ensure_authorized(settings, path):
    if not settings.is_path_authorized(path):
        raise PermissionError(f"Path not authorized: {path}")


def register(mcp: MCPServer, ctx: ServerContext) -> None:
    settings = ctx.settings

    @mcp.tool(name="lmms_create_pattern", description="Create a new empty pattern on a track.")
    def lmms_create_pattern(project_path: str, track: Any, steps: int = 16, name: str = "", dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.create_pattern(engine, track, steps=steps, name=name)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "steps": steps}

    @mcp.tool(name="lmms_add_notes", description="Add notes to a pattern.")
    def lmms_add_notes(project_path: str, track: Any, pattern_index: int = 0, notes: list[dict[str, Any]] | None = None, dry_run: bool = False) -> dict:
        if not notes:
            raise ValidationError("notes list is required")
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.add_notes(engine, track, pattern_index, notes)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "added": len(notes)}

    @mcp.tool(name="lmms_replace_notes", description="Replace all notes in a pattern.")
    def lmms_replace_notes(project_path: str, track: Any, pattern_index: int = 0, notes: list[dict[str, Any]] | None = None, dry_run: bool = False) -> dict:
        if notes is None:
            notes = []
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.replace_notes(engine, track, pattern_index, notes)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "note_count": len(notes)}

    @mcp.tool(name="lmms_edit_notes", description="Edit notes matching criteria (pitch/position) with new values.")
    def lmms_edit_notes(project_path: str, track: Any, pattern_index: int = 0, match: dict[str, Any] | None = None, values: dict[str, Any] | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        match = match or {}
        values = values or {}
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            # remove matching then add updated? Simpler: transpose/edit via remove+add not exact.
            # Implement velocity edit in place.
            track_el = engine.get_track(track)
            if track_el is None:
                raise ProjectError("Track not found")
            patterns = track_el.findall("pattern")
            if pattern_index >= len(patterns):
                raise ProjectError("Pattern index out of range")
            pat = patterns[pattern_index]
            for n in pat.findall("note"):
                ok = True
                if "pitch" in match:
                    # Support both MIDI numbers and note names
                    match_pitch = match["pitch"]
                    if isinstance(match_pitch, str):
                        try:
                            match_pitch = pitch.note_name_to_midi(match_pitch)
                        except ValueError:
                            try:
                                match_pitch = int(match_pitch)
                            except ValueError:
                                ok = False
                    if ok and int(n.get("key", -1)) != int(match_pitch):
                        ok = False
                if "position" in match and int(n.get("pos", -1)) != int(match["position"]):
                    ok = False
                if "position_range" in match:
                    lo, hi = match["position_range"]
                    pos = int(n.get("pos", -1))
                    if not (int(lo) <= pos <= int(hi)):
                        ok = False
                if "pitch_range" in match:
                    lo, hi = match["pitch_range"]
                    key = int(n.get("key", -1))
                    if not (int(lo) <= key <= int(hi)):
                        ok = False
                if ok:
                    if "velocity" in values:
                        n.set("vol", str(values["velocity"]))
                    if "pan" in values:
                        n.set("pan", str(values["pan"]))
                    if "duration_ticks" in values:
                        n.set("len", str(values["duration_ticks"]))
                    if "pitch" in values:
                        new_pitch = values["pitch"]
                        if isinstance(new_pitch, str):
                            try:
                                new_pitch = pitch.note_name_to_midi(new_pitch)
                            except ValueError:
                                try:
                                    new_pitch = int(new_pitch)
                                except ValueError:
                                    pass
                        n.set("key", str(new_pitch))

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run}

    @mcp.tool(name="lmms_remove_notes", description="Remove notes by pitch and/or position.")
    def lmms_remove_notes(project_path: str, track: Any, pattern_index: int = 0, pitch: int | None = None, position: int | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.remove_notes(engine, track, pattern_index, pitch=pitch, position=position)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run}

    @mcp.tool(name="lmms_transpose_notes", description="Transpose notes in a pattern by semitones.")
    def lmms_transpose_notes(project_path: str, track: Any, pattern_index: int = 0, semitones: int = 0, pitch_filter: int | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.transpose_notes(engine, track, pattern_index, semitones, pitch_filter=pitch_filter)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "semitones": semitones}

    @mcp.tool(name="lmms_duplicate_pattern", description="Duplicate a pattern on the same track.")
    def lmms_duplicate_pattern(project_path: str, track: Any, pattern_index: int = 0, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.duplicate_pattern(engine, track, pattern_index)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run}

    @mcp.tool(name="lmms_add_track", description="Add an instrument track.")
    def lmms_add_track(project_path: str, name: str, instrument: str = "tripleoscillator", dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            track_ops.add_instrument_track(engine, name, instrument)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "name": name, "instrument": instrument}

    @mcp.tool(name="lmms_remove_track", description="Remove a track by index or name.")
    def lmms_remove_track(project_path: str, track: Any, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            track_ops.remove_track(engine, track)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run}

    @mcp.tool(name="lmms_set_track_settings", description="Set track settings (name, mute, solo, volume, pan, pitch).")
    def lmms_set_track_settings(project_path: str, track: Any, name: str | None = None, muted: bool | None = None, solo: bool | None = None, vol: int | None = None, pan: int | None = None, pitch: int | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            track_ops.set_track_settings(engine, track, name=name, muted=muted, solo=solo, vol=vol, pan=pan, pitch=pitch)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run}

    @mcp.tool(name="lmms_arrange_pattern", description="Place a pattern on a track at a position (ticks).")
    def lmms_arrange_pattern(project_path: str, track: Any, source_pattern_index: int = 0, position_ticks: int = 0, repeat: int = 1, spacing_ticks: int | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            arrangement.place_pattern(engine, track, source_pattern_index, position_ticks, repeat=repeat, spacing_ticks=spacing_ticks)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "repeat": repeat}

    @mcp.tool(name="lmms_get_pattern_notes", description="Get notes from a pattern.")
    def lmms_get_pattern_notes(project_path: str, track: Any, pattern_index: int = 0) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        notes = note_ops.get_pattern_notes(engine, track, pattern_index)
        return {"notes": notes, "count": len(notes)}

    # Utility tools for pitch/timing (no project needed)
    @mcp.tool(name="lmms_pitch_to_midi", description="Convert note name to MIDI number (C4=60).")
    def lmms_pitch_to_midi(note_name: str) -> dict:
        return {"midi": pitch.note_name_to_midi(note_name)}

    @mcp.tool(name="lmms_midi_to_pitch", description="Convert MIDI number to note name (C4=60).")
    def lmms_midi_to_pitch(midi: int) -> dict:
        return {"note": pitch.midi_to_note_name(midi)}

    @mcp.tool(name="lmms_chord", description="Generate chord MIDI notes.")
    def lmms_chord(root: str, chord_type: str = "major", inversion: int = 0) -> dict:
        root_midi = pitch.note_name_to_midi(root)
        return {"notes": pitch.chord(root_midi, chord_type, inversion)}

    @mcp.tool(name="lmms_scale", description="Generate scale MIDI notes.")
    def lmms_scale(root: str, scale_type: str = "major", octaves: int = 1) -> dict:
        root_midi = pitch.note_name_to_midi(root)
        return {"notes": pitch.scale_notes(root_midi, scale_type, octaves)}

    @mcp.tool(name="lmms_timing_convert", description="Convert bars/beats/steps to ticks.")
    def lmms_timing_convert(bars: float = 0, beats: float = 0, steps: float = 0, numerator: int = 4, denominator: int = 4) -> dict:
        return {
            "ticks": timing.bars_to_ticks(bars, numerator, denominator)
            + timing.beats_to_ticks(beats, numerator, denominator)
            + timing.steps_to_ticks(steps, numerator, denominator),
            "ticks_per_bar": timing.ticks_per_bar(numerator, denominator),
        }

    @mcp.tool(name="lmms_arrange_sections", description="Arrange a pattern across song sections defined by bar counts.")
    def lmms_arrange_sections(project_path: str, track: Any, pattern_index: int = 0, section_bars: list[int] | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        if not section_bars:
            raise ValidationError("section_bars is required")
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            arrangement.arrange_sections(engine, track, pattern_index, section_bars)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.last_project_backup = str(tx._backup_path) if tx._backup_path else None
        ctx.last_project_path = project_path
        return {"ok": True, "dry_run": dry_run, "sections": len(section_bars)}