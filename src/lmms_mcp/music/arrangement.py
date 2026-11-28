"""Song arrangement helpers."""

from __future__ import annotations

import copy

from ..core.errors import ValidationError
from ..project.engine import ProjectEngine
from .timing import ticks_per_bar as compute_ticks_per_bar


def _track(engine: ProjectEngine, selector):
    t = engine.get_track(selector)
    if t is None:
        raise ValueError(f"Track not found: {selector}")
    return t


def place_pattern(engine: ProjectEngine, track_selector, source_pattern_index: int, position_ticks: int, *, repeat: int = 1, spacing_ticks: int | None = None) -> int:
    track = _track(engine, track_selector)
    patterns = track.findall("pattern")
    if source_pattern_index < 0 or source_pattern_index >= len(patterns):
        raise ValidationError(f"Source pattern index {source_pattern_index} out of range (have {len(patterns)})")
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


def arrange_sections(engine: ProjectEngine, track_selector, pattern_index: int, section_bars: list[int], ticks_per_bar: int | None = None) -> int:
    track = _track(engine, track_selector)
    patterns = track.findall("pattern")
    if pattern_index < 0 or pattern_index >= len(patterns):
        raise ValidationError(f"Pattern index {pattern_index} out of range (have {len(patterns)})")
    if ticks_per_bar is None:
        numerator, denominator = engine.time_signature()
        ticks_per_bar = compute_ticks_per_bar(int(numerator or 4), int(denominator or 4))
    src = patterns[pattern_index]
    pos = 0
    placed = 0
    for bars in section_bars:
        clone = copy.deepcopy(src)
        clone.set("pos", str(pos))
        track.append(clone)
        placed += 1
        pos += int(bars) * ticks_per_bar
    return placed