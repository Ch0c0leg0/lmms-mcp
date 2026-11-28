# Musical Engine

## Pitch

- Convention: C4 = MIDI 60.
- Supports note names, octaves, accidentals, enharmonic equivalents, transposition, chords, scales, intervals.

## Timing

- Default resolution: 192 ticks per bar (4/4).
- Ticks per bar scales with time signature: 192 * numerator / denominator.
- Quarter note = ticks_per_beat; durations supported: whole, half, quarter, eighth, sixteenth, thirtysecond.

## Notes

- Attributes: key (MIDI), pos (ticks), len (ticks), vol (velocity), pan, type (0 regular, 1 step).
- Operations: add, replace, remove, transpose, edit, quantize (via tick quantization), duplicate pattern.

## Tracks and Arrangement

- Add/remove instrument tracks.
- Track settings: name, mute, solo, volume, pan, pitch.
- Pattern creation, duplication, placement at tick positions.

## MCP Tools

- lmms_create_pattern, lmms_add_notes, lmms_replace_notes, lmms_edit_notes, lmms_remove_notes, lmms_transpose_notes, lmms_duplicate_pattern
- lmms_add_track, lmms_remove_track, lmms_set_track_settings, lmms_arrange_pattern, lmms_get_pattern_notes
- lmms_pitch_to_midi, lmms_midi_to_pitch, lmms_chord, lmms_scale, lmms_timing_convert