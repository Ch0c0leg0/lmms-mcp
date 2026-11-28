"""Song arrangement helpers."""

from __future__ import annotations

import copy

from ..project.engine import ProjectEngine


def _track(engine: ProjectEngine, selector):
    t = engine.get_track(selector)
    if t is None:
        raise ValueError(f"Track not found: {selector}")
    return t


def place_pattern(engine: ProjectEngine, track_selector, source_pattern_index: int, position_ticks: int, *, repeat: int = 1, spacing_ticks: int | None = None) -> int:
    track = _track(engine, track_selector)
    patterns = track.findall("pattern")
    if source_pattern_index >= len(patterns):
        raise ValueError("Source pattern index out of range")
    src = patterns[source_pattern_index]
    if spacing_ticks is not None:
        spacing = spacing_ticks
    else:
        # Calculate spacing from pattern steps (12 ticks per step at 4/4)
        steps = int(src.get("steps", "16"))
        spacing = steps * 12
    placed = 0
    for i in range(repeat):
        clone = copy.deepcopy(src)
        clone.set("pos", str(position_ticks + i * spacing))
        track.append(clone)
        placed += 1
    return placed


def add_empty_pattern_at(engine: ProjectEngine, track_selector, position_ticks: int, steps: int = 16, name: str = "") -> None:
    track = _track(engine, track_selector)
    pattern = track.makeelement("pattern", {"steps": str(steps), "pos": str(position_ticks), "type": "0", "muted": "0", "name": name})
    track.append(pattern)


def arrange_sections(engine: ProjectEngine, track_selector, pattern_index: int, section_bars: list[int], ticks_per_bar: int = 192) -> int:
    track = _track(engine, track_selector)
    patterns = track.findall("pattern")
    if pattern_index >= len(patterns):
        raise ValueError("Pattern index out of range")
    src = patterns[pattern_index]
    pos = 0
    placed = 0
    for bars in section_bars:
        clone = copy.deepcopy(src)
        clone.set("pos", str(pos))
        track.append(clone)
        placed += 1
        pos += bars * ticks_per_bar
    return placed