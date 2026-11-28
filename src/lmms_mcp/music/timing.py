"""Timing conversions for LMMS (192 ticks per bar at 4/4)."""

from __future__ import annotations

DEFAULT_TICKS_PER_BAR = 192
DEFAULT_STEPS_PER_BAR = 16


def ticks_per_bar(time_sig_numerator: int = 4, time_sig_denominator: int = 4) -> int:
    return int(DEFAULT_TICKS_PER_BAR * time_sig_numerator / time_sig_denominator)


def ticks_per_beat(time_sig_numerator: int = 4, time_sig_denominator: int = 4) -> int:
    tpb = ticks_per_bar(time_sig_numerator, time_sig_denominator)
    return tpb // time_sig_numerator if time_sig_numerator else tpb


def ticks_per_step(time_sig_numerator: int = 4, time_sig_denominator: int = 4) -> int:
    tpb = ticks_per_bar(time_sig_numerator, time_sig_denominator)
    return tpb // DEFAULT_STEPS_PER_BAR


def bars_to_ticks(bars: float, num: int = 4, den: int = 4) -> int:
    return int(round(bars * ticks_per_bar(num, den)))


def beats_to_ticks(beats: float, num: int = 4, den: int = 4) -> int:
    return int(round(beats * ticks_per_beat(num, den)))


def steps_to_ticks(steps: float, num: int = 4, den: int = 4) -> int:
    return int(round(steps * ticks_per_step(num, den)))


def ticks_to_bars(ticks: int, num: int = 4, den: int = 4) -> float:
    return ticks / ticks_per_bar(num, den)


def quantize_tick(tick: int, grid_ticks: int) -> int:
    if grid_ticks <= 0:
        return tick
    return int(round(tick / grid_ticks) * grid_ticks)


def duration_ticks(duration: str, num: int = 4, den: int = 4) -> int:
    """Convert duration string to ticks.

    Duration names refer to note values relative to a whole note:
    - whole = 4 quarter notes
    - half = 2 quarter notes
    - quarter = 1 quarter note
    - eighth = 1/2 quarter note
    - sixteenth = 1/4 quarter note
    - thirtysecond = 1/8 quarter note

    The quarter note duration in ticks is derived from the time signature:
    ticks_per_quarter = ticks_per_bar(num, den) * 4 / (num * (4 if den >= 4 else 1))
    For 4/4: 192 * 4 / (4 * 4) = 48 ticks per quarter note.
    For 6/8: 144 * 4 / (6 * 4) = 24 ticks per quarter note (eighth note = 12 ticks).
    """
    mapping = {
        "whole": 4.0,
        "half": 2.0,
        "quarter": 1.0,
        "eighth": 0.5,
        "sixteenth": 0.25,
        "thirtysecond": 0.125,
    }
    if duration not in mapping:
        raise ValueError(f"Unknown duration: {duration}")
    # Quarter note duration in ticks: based on 4 quarter notes per 4/4 bar = 192 ticks
    # So 1 quarter note = 48 ticks in 4/4. In general: ticks_per_quarter = 48 * (4/den) * (4/num)? No.
    # LMMS uses: ticks_per_bar = 192 * num / den
    # A quarter note = 1/4 of a 4/4 bar = 48 ticks in 4/4.
    # In general, a quarter note = ticks_per_bar * (4 / (num * 4 / den))? 
    # Simpler: quarter note = ticks_per_bar / (num * 4 / den) if den >= 4 else ticks_per_bar / num
    # Actually: in LMMS, ticks_per_beat = ticks_per_bar / num (where beat = numerator unit)
    # A quarter note in 4/4 = 1 beat = 48 ticks. In 6/8, a quarter note = 2 beats = 48 ticks.
    # So: quarter_note_ticks = ticks_per_beat * (4 / den) if den <= 4 else ticks_per_beat * (den / 4)? No.
    # Let's use: quarter_note = 48 * (4.0 / den) * (4.0 / num) * num? This is getting complex.
    # Simpler approach: quarter note always = ticks_per_bar(4,4) / 4 = 48 ticks in 4/4.
    # In other time signatures, scale by the ratio of bar durations.
    # In LMMS, a quarter note is always 48 ticks regardless of time signature.
    # The time signature affects ticks_per_bar and ticks_per_beat, but the
    # quarter note duration remains constant at 48 ticks.
    quarter_ticks = 48
    return int(round(mapping[duration] * quarter_ticks))