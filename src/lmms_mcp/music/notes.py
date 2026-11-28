"""Note-level operations on LMMS projects."""

from __future__ import annotations

import copy
import random
from typing import Any

from ..core.errors import ValidationError
from ..project.engine import ProjectEngine
from .pitch import note_name_to_midi, midi_to_note_name
from .timing import duration_ticks, ticks_per_bar, quantize_tick


def _track(engine: ProjectEngine, selector):
    t = engine.get_track(selector)
    if t is None:
        raise ValidationError(f"Track not found: {selector}")
    return t


def _ensure_pattern(track, pattern_index: int):
    patterns = track.findall("pattern")
    if pattern_index < 0 or pattern_index >= len(patterns):
        raise ValidationError(
            f"Pattern index {pattern_index} out of range for track "
            f"{track.get('name')!r} (have {len(patterns)})"
        )
    return patterns[pattern_index]


def get_pattern_notes(engine: ProjectEngine, track_selector, pattern_index: int = 0) -> list[dict[str, str]]:
    track = _track(engine, track_selector)
    pattern = _ensure_pattern(track, pattern_index)
    return [dict(n.attrib) for n in pattern.findall("note")]


def _normalize_note(note: dict[str, Any], num: int, den: int) -> dict[str, str]:
    # pitch
    if "pitch" in note:
        pitch = note["pitch"]
        if isinstance(pitch, str):
            try:
                key = note_name_to_midi(pitch)
            except ValueError:
                key = int(pitch)
        else:
            key = int(pitch)
    elif "key" in note:
        key = int(note["key"])
    else:
        raise ValueError("Note requires 'pitch' or 'key'")

    # position
    if "position_ticks" in note:
        pos = int(note["position_ticks"])
    elif "position" in note:
        # bars.beats? assume ticks if int
        pos = int(note["position"])
    elif "bar" in note:
        bar = float(note.get("bar", 1)) - 1
        beat = float(note.get("beat", 1)) - 1
        pos = int(bar * ticks_per_bar(num, den) + beat * (ticks_per_bar(num, den) // num))
    else:
        pos = 0

    # duration
    if "duration_ticks" in note:
        dur = int(note["duration_ticks"])
    elif "duration" in note:
        dur = int(note["duration"])
    elif "duration_name" in note:
        dur = duration_ticks(note["duration_name"], num, den)
    else:
        dur = ticks_per_bar(num, den) // 4  # quarter note default

    vol = int(note.get("velocity", note.get("vol", 100)))
    pan = int(note.get("pan", 0))
    ntype = int(note.get("type", 0))
    return {"key": str(key), "pos": str(pos), "len": str(dur), "vol": str(vol), "pan": str(pan), "type": str(ntype)}


def add_notes(engine: ProjectEngine, track_selector, pattern_index: int, notes: list[dict[str, Any]], num: int = 4, den: int = 4) -> int:
    track = _track(engine, track_selector)
    pattern = _ensure_pattern(track, pattern_index)
    count = 0
    for note in notes:
        attrs = _normalize_note(note, num, den)
        el = pattern.makeelement("note", attrs)
        pattern.append(el)
        count += 1
    return count


def replace_notes(engine: ProjectEngine, track_selector, pattern_index: int, notes: list[dict[str, Any]], num: int = 4, den: int = 4) -> int:
    track = _track(engine, track_selector)
    pattern = _ensure_pattern(track, pattern_index)
    for n in list(pattern.findall("note")):
        pattern.remove(n)
    return add_notes(engine, track_selector, pattern_index, notes, num, den)


def remove_notes(engine: ProjectEngine, track_selector, pattern_index: int, *, pitch: int | None = None, position: int | None = None) -> int:
    track = _track(engine, track_selector)
    pattern = _ensure_pattern(track, pattern_index)
    removed = 0
    for n in list(pattern.findall("note")):
        if pitch is not None and int(n.get("key", -1)) != pitch:
            continue
        if position is not None and int(n.get("pos", -1)) != position:
            continue
        pattern.remove(n)
        removed += 1
    return removed


def transpose_notes(engine: ProjectEngine, track_selector, pattern_index: int, semitones: int, *, pitch_filter: int | None = None) -> int:
    track = _track(engine, track_selector)
    pattern = _ensure_pattern(track, pattern_index)
    count = 0
    for n in pattern.findall("note"):
        key = int(n.get("key", 0))
        if pitch_filter is not None and key != pitch_filter:
            continue
        new_key = key + semitones
        if 0 <= new_key <= 127:
            n.set("key", str(new_key))
            count += 1
    return count


def create_pattern(engine: ProjectEngine, track_selector, steps: int = 16, name: str | None = None) -> int:
    track = _track(engine, track_selector)
    # find trackcontainer? pattern directly under track
    pattern = track.makeelement("pattern", {"steps": str(steps), "pos": "0", "type": "0", "muted": "0", "name": name or ""})
    track.append(pattern)
    # return index
    return len(track.findall("pattern")) - 1


def duplicate_pattern(engine: ProjectEngine, track_selector, pattern_index: int) -> int:
    track = _track(engine, track_selector)
    patterns = track.findall("pattern")
    if pattern_index < 0 or pattern_index >= len(patterns):
        raise ValidationError(f"Pattern index {pattern_index} out of range (have {len(patterns)})")
    new_el = copy.deepcopy(patterns[pattern_index])
    # Place the copy after the original instead of stacking both at the same pos.
    try:
        old_pos = int(new_el.get("pos", "0"))
        steps = int(new_el.get("steps", "16"))
    except ValueError:
        old_pos, steps = 0, 16
    new_el.set("pos", str(old_pos + steps * 12))
    track.append(new_el)
    return len(track.findall("pattern")) - 1


def _match_note(note, match: dict[str, Any] | None) -> bool:
    if not match:
        return True
    try:
        key = int(note.get("key", "0"))
        pos = int(note.get("pos", "0"))
        length = int(note.get("len", "0"))
        velocity = int(note.get("vol", "100"))
    except ValueError:
        return False
    if "pitch" in match and key != int(match["pitch"]):
        return False
    if "position" in match and pos != int(match["position"]):
        return False
    if "position_range" in match:
        low, high = match["position_range"]
        if not int(low) <= pos <= int(high):
            return False
    if "pitch_range" in match:
        low, high = match["pitch_range"]
        if not int(low) <= key <= int(high):
            return False
    if "min_velocity" in match and velocity < int(match["min_velocity"]):
        return False
    if "max_velocity" in match and velocity > int(match["max_velocity"]):
        return False
    if "min_length" in match and length < int(match["min_length"]):
        return False
    if "max_length" in match and length > int(match["max_length"]):
        return False
    return True


def edit_notes(
    engine: ProjectEngine,
    track_selector,
    pattern_index: int,
    *,
    match: dict[str, Any] | None = None,
    values: dict[str, Any] | None = None,
) -> int:
    """Edit note attributes in place and return the number of changed notes."""
    pattern = _ensure_pattern(_track(engine, track_selector), pattern_index)
    if not values:
        return 0
    allowed = {"key", "pos", "len", "vol", "pan", "type"}
    unknown = set(values) - allowed
    if unknown:
        raise ValidationError(f"Unknown note properties: {sorted(unknown)}")
    changed = 0
    for note in pattern.findall("note"):
        if not _match_note(note, match):
            continue
        for prop, value in values.items():
            if prop == "key" and isinstance(value, str):
                try:
                    value = note_name_to_midi(value)
                except ValueError:
                    pass
            try:
                numeric = int(value)
            except (TypeError, ValueError) as exc:
                raise ValidationError(f"Invalid value for {prop}: {value!r}") from exc
            if prop == "key" and not 0 <= numeric <= 127:
                raise ValidationError(f"Pitch out of MIDI range (0-127): {numeric}")
            if prop == "vol":
                numeric = max(0, min(200, numeric))
            if prop == "pan":
                numeric = max(-100, min(100, numeric))
            note.set(prop, str(numeric))
        changed += 1
    return changed


def quantize_notes(
    engine: ProjectEngine,
    track_selector,
    pattern_index: int,
    *,
    grid_ticks: int = 48,
    match: dict[str, Any] | None = None,
) -> int:
    """Snap note positions and lengths to a grid (default: 1/16 note = 48 ticks)."""
    if grid_ticks <= 0:
        raise ValidationError("grid_ticks must be positive")
    pattern = _ensure_pattern(_track(engine, track_selector), pattern_index)
    changed = 0
    for note in pattern.findall("note"):
        if not _match_note(note, match):
            continue
        pos = int(note.get("pos", "0"))
        length = int(note.get("len", "0"))
        new_pos = quantize_tick(pos, grid_ticks)
        new_len = max(grid_ticks, quantize_tick(length, grid_ticks))
        if new_pos != pos or new_len != length:
            note.set("pos", str(new_pos))
            note.set("len", str(new_len))
            changed += 1
    return changed


def humanize_notes(
    engine: ProjectEngine,
    track_selector,
    pattern_index: int,
    *,
    timing_ticks: int = 0,
    velocity_range: int = 0,
    seed: int | None = None,
    match: dict[str, Any] | None = None,
) -> int:
    """Apply deterministic random timing/velocity variation to notes."""
    rng = random.Random(seed)
    pattern = _ensure_pattern(_track(engine, track_selector), pattern_index)
    changed = 0
    for note in pattern.findall("note"):
        if not _match_note(note, match):
            continue
        pos = int(note.get("pos", "0"))
        velocity = int(note.get("vol", "100"))
        if timing_ticks:
            pos = max(0, pos + rng.randint(-timing_ticks, timing_ticks))
            note.set("pos", str(pos))
        if velocity_range:
            velocity = max(0, min(200, velocity + rng.randint(-velocity_range, velocity_range)))
            note.set("vol", str(velocity))
        changed += 1
    return changed


def scale_velocity(
    engine: ProjectEngine,
    track_selector,
    pattern_index: int,
    *,
    factor: float = 1.0,
    offset: int = 0,
    match: dict[str, Any] | None = None,
) -> int:
    """Scale and offset note velocities, clamped to LMMS's 0-200 range."""
    pattern = _ensure_pattern(_track(engine, track_selector), pattern_index)
    changed = 0
    for note in pattern.findall("note"):
        if not _match_note(note, match):
            continue
        value = int(int(note.get("vol", "100")) * factor + offset)
        note.set("vol", str(max(0, min(200, value))))
        changed += 1
    return changed


def reverse_notes(
    engine: ProjectEngine,
    track_selector,
    pattern_index: int,
    *,
    span_ticks: int | None = None,
) -> int:
    """Mirror note positions inside a pattern or an explicit tick span."""
    pattern = _ensure_pattern(_track(engine, track_selector), pattern_index)
    notes = pattern.findall("note")
    if not notes:
        return 0
    if span_ticks is None:
        steps = int(pattern.get("steps", "16"))
        span_ticks = steps * 12
    if span_ticks <= 0:
        raise ValidationError("span_ticks must be positive")
    for note in notes:
        pos = int(note.get("pos", "0"))
        length = int(note.get("len", "0"))
        note.set("pos", str(max(0, span_ticks - pos - length)))
    return len(notes)


def generate_notes(
    engine: ProjectEngine,
    track_selector,
    pattern_index: int,
    pitches: list[int],
    *,
    start_tick: int = 0,
    step_ticks: int = 48,
    length_ticks: int = 48,
    velocity: int = 100,
) -> int:
    """Append a sequence of MIDI notes to a pattern."""
    if step_ticks <= 0 or length_ticks <= 0:
        raise ValidationError("step_ticks and length_ticks must be positive")
    pattern = _ensure_pattern(_track(engine, track_selector), pattern_index)
    for offset, pitch in enumerate(pitches):
        key = int(pitch)
        if not 0 <= key <= 127:
            raise ValidationError(f"Pitch out of MIDI range (0-127): {key}")
        pattern.append(
            pattern.makeelement(
                "note",
                {
                    "key": str(key),
                    "pos": str(start_tick + offset * step_ticks),
                    "len": str(length_ticks),
                    "vol": str(max(0, min(200, int(velocity)))),
                    "pan": "0",
                    "type": "0",
                },
            )
        )
    return len(pitches)


def pattern_summary(engine: ProjectEngine, track_selector, pattern_index: int) -> dict[str, Any]:
    """Return statistical information about a pattern."""
    pattern = _ensure_pattern(_track(engine, track_selector), pattern_index)
    notes = [dict(n.attrib) for n in pattern.findall("note")]
    keys = [int(n.get("key", "0")) for n in notes]
    positions = [int(n.get("pos", "0")) for n in notes]
    lengths = [int(n.get("len", "0")) for n in notes]
    return {
        "name": pattern.get("name", ""),
        "steps": int(pattern.get("steps", "16")),
        "position": int(pattern.get("pos", "0")),
        "muted": pattern.get("muted", "0") == "1",
        "note_count": len(notes),
        "min_pitch": min(keys) if keys else None,
        "max_pitch": max(keys) if keys else None,
        "min_pitch_name": midi_to_note_name(min(keys)) if keys else None,
        "max_pitch_name": midi_to_note_name(max(keys)) if keys else None,
        "first_tick": min(positions) if positions else None,
        "last_tick": max(p + l for p, l in zip(positions, lengths)) if notes else None,
    }


def set_pattern_properties(
    engine: ProjectEngine,
    track_selector,
    pattern_index: int,
    *,
    name: str | None = None,
    steps: int | None = None,
    position_ticks: int | None = None,
    muted: bool | None = None,
) -> dict[str, Any]:
    """Update pattern metadata without touching its notes."""
    pattern = _ensure_pattern(_track(engine, track_selector), pattern_index)
    if name is not None:
        pattern.set("name", name)
    if steps is not None:
        if steps <= 0:
            raise ValidationError("steps must be positive")
        pattern.set("steps", str(steps))
    if position_ticks is not None:
        if position_ticks < 0:
            raise ValidationError("position_ticks must be non-negative")
        pattern.set("pos", str(position_ticks))
    if muted is not None:
        pattern.set("muted", "1" if muted else "0")
    return dict(pattern.attrib)


def copy_pattern_to_track(
    engine: ProjectEngine,
    source_track,
    source_pattern_index: int,
    destination_track,
    *,
    position_ticks: int | None = None,
) -> int:
    """Copy a pattern from one track to another, returning the new pattern index."""
    source = _ensure_pattern(_track(engine, source_track), source_pattern_index)
    destination = _track(engine, destination_track)
    new_el = copy.deepcopy(source)
    if position_ticks is not None:
        new_el.set("pos", str(position_ticks))
    destination.append(new_el)
    return len(destination.findall("pattern")) - 1