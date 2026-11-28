import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from lmms_mcp.music.pitch import note_name_to_midi, midi_to_note_name, chord, scale_notes, transpose
from lmms_mcp.music.timing import ticks_per_bar, duration_ticks, bars_to_ticks, quantize_tick


def test_pitch_roundtrip():
    for midi in range(128):
        name = midi_to_note_name(midi)
        assert note_name_to_midi(name) == midi


def test_pitch_convention():
    assert note_name_to_midi("C4") == 60
    assert note_name_to_midi("A4") == 69
    assert midi_to_note_name(60) == "C4"


def test_chord_and_scale():
    assert chord("C4", "major") == [60, 64, 67]
    assert scale_notes("C4", "major", 1) == [60, 62, 64, 65, 67, 69, 71]


def test_transpose():
    assert transpose(60, 12) == 72
    assert transpose(60, -12) == 48


def test_timing():
    assert ticks_per_bar(4, 4) == 192
    assert duration_ticks("quarter", 4, 4) == 48
    assert bars_to_ticks(1, 4, 4) == 192
    assert quantize_tick(50, 48) == 48