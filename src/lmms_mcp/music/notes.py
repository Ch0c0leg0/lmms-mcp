"""Note-level operations on LMMS projects."""

from __future__ import annotations

import copy
from typing import Any

from ..project.engine import ProjectEngine
from .pitch import note_name_to_midi
from .timing import duration_ticks, ticks_per_bar


def _track(engine: ProjectEngine, selector):
    t = engine.get_track(selector)
    if t is None:
        raise ValueError(f"Track not found: {selector}")
    return t


def _ensure_pattern(track, pattern_index: int):
    patterns = track.findall("pattern")
    if pattern_index >= len(patterns):
        raise ValueError(f"Pattern index {pattern_index} out of range (have {len(patterns)})")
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
    if pattern_index >= len(patterns):
        raise ValueError("Pattern index out of range")
    new_el = copy.deepcopy(patterns[pattern_index])
    track.append(new_el)
    return len(track.findall("pattern")) - 1