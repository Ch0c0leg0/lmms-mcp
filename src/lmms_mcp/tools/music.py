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
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.create_pattern(engine, track, steps=steps, name=name)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "steps": steps}

    @mcp.tool(name="lmms_add_notes", description="Add notes to a pattern.")
    def lmms_add_notes(project_path: str, track: Any, pattern_index: int = 0, notes: list[dict[str, Any]] | None = None, dry_run: bool = False) -> dict:
        if not notes:
            raise ValidationError("notes list is required")
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.add_notes(engine, track, pattern_index, notes)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "added": len(notes)}

    @mcp.tool(name="lmms_replace_notes", description="Replace all notes in a pattern.")
    def lmms_replace_notes(project_path: str, track: Any, pattern_index: int = 0, notes: list[dict[str, Any]] | None = None, dry_run: bool = False) -> dict:
        if notes is None:
            notes = []
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.replace_notes(engine, track, pattern_index, notes)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "note_count": len(notes)}

    @mcp.tool(name="lmms_edit_notes", description="Edit notes matching criteria (pitch/position/ranges) with new values.")
    def lmms_edit_notes(project_path: str, track: Any, pattern_index: int = 0, match: dict[str, Any] | None = None, values: dict[str, Any] | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        normalized_match = dict(match or {})
        if "pitch" in normalized_match and isinstance(normalized_match["pitch"], str):
            try:
                normalized_match["pitch"] = pitch.note_name_to_midi(normalized_match["pitch"])
            except ValueError:
                pass
        field_map = {"velocity": "vol", "duration_ticks": "len", "position": "pos", "pitch": "key"}
        normalized_values = {field_map.get(k, k): v for k, v in (values or {}).items()}
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        changed = 0

        def change(engine: ProjectEngine) -> None:
            nonlocal changed
            changed = note_ops.edit_notes(engine, track, pattern_index, match=normalized_match, values=normalized_values)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "changed": changed}

    @mcp.tool(name="lmms_remove_notes", description="Remove notes by pitch and/or position.")
    def lmms_remove_notes(project_path: str, track: Any, pattern_index: int = 0, pitch: int | None = None, position: int | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.remove_notes(engine, track, pattern_index, pitch=pitch, position=position)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run}

    @mcp.tool(name="lmms_transpose_notes", description="Transpose notes in a pattern by semitones.")
    def lmms_transpose_notes(project_path: str, track: Any, pattern_index: int = 0, semitones: int = 0, pitch_filter: int | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.transpose_notes(engine, track, pattern_index, semitones, pitch_filter=pitch_filter)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "semitones": semitones}

    @mcp.tool(name="lmms_duplicate_pattern", description="Duplicate a pattern on the same track.")
    def lmms_duplicate_pattern(project_path: str, track: Any, pattern_index: int = 0, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            note_ops.duplicate_pattern(engine, track, pattern_index)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run}

    @mcp.tool(name="lmms_add_track", description="Add an instrument track.")
    def lmms_add_track(project_path: str, name: str, instrument: str = "tripleoscillator", dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            track_ops.add_instrument_track(engine, name, instrument)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "name": name, "instrument": instrument}

    @mcp.tool(name="lmms_remove_track", description="Remove a track by index or name.")
    def lmms_remove_track(project_path: str, track: Any, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            track_ops.remove_track(engine, track)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run}

    @mcp.tool(name="lmms_set_track_settings", description="Set track settings (name, mute, solo, volume, pan, pitch).")
    def lmms_set_track_settings(project_path: str, track: Any, name: str | None = None, muted: bool | None = None, solo: bool | None = None, vol: int | None = None, pan: int | None = None, pitch: int | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            track_ops.set_track_settings(engine, track, name=name, muted=muted, solo=solo, vol=vol, pan=pan, pitch=pitch)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run}

    @mcp.tool(name="lmms_arrange_pattern", description="Place a pattern on a track at a position (ticks).")
    def lmms_arrange_pattern(project_path: str, track: Any, source_pattern_index: int = 0, position_ticks: int = 0, repeat: int = 1, spacing_ticks: int | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)

        def change(engine: ProjectEngine) -> None:
            arrangement.place_pattern(engine, track, source_pattern_index, position_ticks, repeat=repeat, spacing_ticks=spacing_ticks)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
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
        settings.require_write()
        settings.require_backup()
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
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "sections": len(section_bars)}

    @mcp.tool(name="lmms_quantize_notes", description="Snap note positions and lengths to a timing grid.")
    def lmms_quantize_notes(project_path: str, track: Any, pattern_index: int = 0, grid_ticks: int = 48, match: dict[str, Any] | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        changed = 0

        def change(engine: ProjectEngine) -> None:
            nonlocal changed
            changed = note_ops.quantize_notes(engine, track, pattern_index, grid_ticks=grid_ticks, match=match)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "changed": changed, "grid_ticks": grid_ticks}

    @mcp.tool(name="lmms_humanize_notes", description="Apply deterministic random timing and velocity variation to notes.")
    def lmms_humanize_notes(project_path: str, track: Any, pattern_index: int = 0, timing_ticks: int = 0, velocity_range: int = 0, seed: int | None = None, match: dict[str, Any] | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        changed = 0

        def change(engine: ProjectEngine) -> None:
            nonlocal changed
            changed = note_ops.humanize_notes(
                engine, track, pattern_index,
                timing_ticks=timing_ticks, velocity_range=velocity_range, seed=seed, match=match,
            )

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "changed": changed}

    @mcp.tool(name="lmms_scale_velocity", description="Scale and offset note velocities across a pattern.")
    def lmms_scale_velocity(project_path: str, track: Any, pattern_index: int = 0, factor: float = 1.0, offset: int = 0, match: dict[str, Any] | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        changed = 0

        def change(engine: ProjectEngine) -> None:
            nonlocal changed
            changed = note_ops.scale_velocity(engine, track, pattern_index, factor=factor, offset=offset, match=match)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "changed": changed}

    @mcp.tool(name="lmms_reverse_notes", description="Mirror note positions inside a pattern.")
    def lmms_reverse_notes(project_path: str, track: Any, pattern_index: int = 0, span_ticks: int | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        changed = 0

        def change(engine: ProjectEngine) -> None:
            nonlocal changed
            changed = note_ops.reverse_notes(engine, track, pattern_index, span_ticks=span_ticks)

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "changed": changed}

    @mcp.tool(name="lmms_generate_notes", description="Generate a sequence of MIDI notes from a pitch list.")
    def lmms_generate_notes(project_path: str, track: Any, pattern_index: int = 0, notes: list[int] | None = None, start_tick: int = 0, step_ticks: int = 48, length_ticks: int = 48, velocity: int = 100, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if not notes:
            raise ValidationError("notes is required (list of MIDI pitch numbers)")
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        added = 0

        def change(engine: ProjectEngine) -> None:
            nonlocal added
            added = note_ops.generate_notes(
                engine, track, pattern_index, notes,
                start_tick=start_tick, step_ticks=step_ticks, length_ticks=length_ticks, velocity=velocity,
            )

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "added": added}

    @mcp.tool(name="lmms_generate_chord_notes", description="Generate chord notes into a pattern from a root and chord type.")
    def lmms_generate_chord_notes(project_path: str, track: Any, pattern_index: int = 0, root: str = "C4", chord_type: str = "major", inversion: int = 0, start_tick: int = 0, step_ticks: int = 48, length_ticks: int = 48, velocity: int = 100, dry_run: bool = False) -> dict:
        pitches = pitch.chord(root, chord_type, inversion)
        return lmms_generate_notes(project_path, track, pattern_index, pitches, start_tick=start_tick, step_ticks=step_ticks, length_ticks=length_ticks, velocity=velocity, dry_run=dry_run)

    @mcp.tool(name="lmms_generate_scale_notes", description="Generate scale notes into a pattern from a root and scale type.")
    def lmms_generate_scale_notes(project_path: str, track: Any, pattern_index: int = 0, root: str = "C4", scale_type: str = "major", octaves: int = 1, start_tick: int = 0, step_ticks: int = 48, length_ticks: int = 48, velocity: int = 100, dry_run: bool = False) -> dict:
        pitches = pitch.scale_notes(root, scale_type, octaves)
        return lmms_generate_notes(project_path, track, pattern_index, pitches, start_tick=start_tick, step_ticks=step_ticks, length_ticks=length_ticks, velocity=velocity, dry_run=dry_run)

    @mcp.tool(name="lmms_get_pattern_summary", description="Return statistics about a pattern.")
    def lmms_get_pattern_summary(project_path: str, track: Any, pattern_index: int = 0) -> dict:
        _ensure_authorized(settings, project_path)
        engine = ProjectEngine.load(project_path)
        return note_ops.pattern_summary(engine, track, pattern_index)

    @mcp.tool(name="lmms_set_pattern_properties", description="Update pattern name, steps, timeline position or mute state.")
    def lmms_set_pattern_properties(project_path: str, track: Any, pattern_index: int = 0, name: str | None = None, steps: int | None = None, position_ticks: int | None = None, muted: bool | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        result = {}

        def change(engine: ProjectEngine) -> None:
            nonlocal result
            result = note_ops.set_pattern_properties(
                engine, track, pattern_index,
                name=name, steps=steps, position_ticks=position_ticks, muted=muted,
            )

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "pattern": result}

    @mcp.tool(name="lmms_copy_pattern_to_track", description="Copy a pattern from one track to another.")
    def lmms_copy_pattern_to_track(project_path: str, source_track: Any, source_pattern_index: int = 0, destination_track: Any = None, position_ticks: int | None = None, dry_run: bool = False) -> dict:
        _ensure_authorized(settings, project_path)
        settings.require_write()
        settings.require_backup()
        if is_file_in_use(project_path):
            raise ProjectError("Project file in use")
        tx = ProjectTransaction(source_path=Path(project_path), backup_dir=Path(settings.backup_directory), dry_run=dry_run)
        new_index = -1

        def change(engine: ProjectEngine) -> None:
            nonlocal new_index
            new_index = note_ops.copy_pattern_to_track(
                engine, source_track, source_pattern_index, destination_track,
                position_ticks=position_ticks,
            )

        tx.begin()
        tx.add_change(change)
        tx.commit()
        ctx.record_change(project_path, str(tx._backup_path) if tx._backup_path else None)
        return {"ok": True, "dry_run": dry_run, "new_pattern_index": new_index}