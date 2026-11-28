"""Pitch utilities using C4 = MIDI 60."""

from __future__ import annotations

NOTE_NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
FLAT_NAMES = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
ENHARMONIC = {"Db": "C#", "Eb": "D#", "Gb": "F#", "Ab": "G#", "Bb": "A#"}

CHORDS = {
    "major": [0, 4, 7],
    "minor": [0, 3, 7],
    "diminished": [0, 3, 6],
    "augmented": [0, 4, 8],
    "major7": [0, 4, 7, 11],
    "minor7": [0, 3, 7, 10],
    "dominant7": [0, 4, 7, 10],
    "sus2": [0, 2, 7],
    "sus4": [0, 5, 7],
}

SCALES = {
    "major": [0, 2, 4, 5, 7, 9, 11],
    "minor": [0, 2, 3, 5, 7, 8, 10],
    "harmonic_minor": [0, 2, 3, 5, 7, 8, 11],
    "pentatonic_major": [0, 2, 4, 7, 9],
    "pentatonic_minor": [0, 3, 5, 7, 10],
    "blues": [0, 3, 5, 6, 7, 10],
    "chromatic": list(range(12)),
}


def note_name_to_midi(name: str) -> int:
    name = name.strip()
    if len(name) < 2:
        raise ValueError(f"Invalid note name: {name}")
    # split accidental and octave
    i = 1
    if len(name) > 2 and name[1] in "#b":
        i = 2
    pitch_part = name[:i]
    octave_part = name[i:]
    if pitch_part in ENHARMONIC:
        pitch_part = ENHARMONIC[pitch_part]
    if pitch_part not in NOTE_NAMES:
        raise ValueError(f"Unknown pitch: {pitch_part}")
    if not octave_part.lstrip("-").isdigit():
        raise ValueError(f"Invalid octave: {octave_part}")
    semitone = NOTE_NAMES.index(pitch_part)
    octave = int(octave_part)
    midi = (octave + 1) * 12 + semitone
    if not (0 <= midi <= 127):
        raise ValueError(f"MIDI note out of range: {midi}")
    return midi


def midi_to_note_name(midi: int, prefer_sharps: bool = True) -> str:
    if not (0 <= midi <= 127):
        raise ValueError(f"MIDI note out of range: {midi}")
    octave = (midi // 12) - 1
    semitone = midi % 12
    names = NOTE_NAMES if prefer_sharps else FLAT_NAMES
    return f"{names[semitone]}{octave}"


def transpose(midi: int, semitones: int) -> int:
    result = midi + semitones
    if not (0 <= result <= 127):
        raise ValueError(f"Transposed note out of range: {result}")
    return result


def chord(root, chord_type: str = "major", inversion: int = 0) -> list[int]:
    if isinstance(root, str):
        root = note_name_to_midi(root)
    if chord_type not in CHORDS:
        raise ValueError(f"Unknown chord type: {chord_type}")
    if inversion < 0:
        raise ValueError("inversion must be non-negative")
    notes = [root + offset for offset in CHORDS[chord_type]]
    # inversion
    for _ in range(inversion):
        notes = notes[1:] + [notes[0] + 12]
    return [n for n in notes if 0 <= n <= 127]


def scale_notes(root, scale_type: str = "major", octaves: int = 1) -> list[int]:
    if isinstance(root, str):
        root = note_name_to_midi(root)
    if scale_type not in SCALES:
        raise ValueError(f"Unknown scale type: {scale_type}")
    if octaves < 1:
        raise ValueError("octaves must be at least 1")
    result = []
    for o in range(octaves):
        for offset in SCALES[scale_type]:
            n = root + offset + o * 12
            if 0 <= n <= 127:
                result.append(n)
    return result


def interval_name(semitones: int) -> str:
    """Return the name of a musical interval given its size in semitones.

    For intervals larger than an octave, the name includes the octave count.
    For example, 13 semitones = "minor second (1 octave)", 24 = "octave (2 octaves)".
    """
    names = {
        0: "unison",
        1: "minor second",
        2: "major second",
        3: "minor third",
        4: "major third",
        5: "perfect fourth",
        6: "tritone",
        7: "perfect fifth",
        8: "minor sixth",
        9: "major sixth",
        10: "minor seventh",
        11: "major seventh",
        12: "octave",
    }
    octaves = abs(semitones) // 12
    remainder = abs(semitones) % 12
    if octaves == 0:
        return names.get(remainder, f"{remainder} semitones")
    if remainder == 0:
        if octaves == 1:
            return "octave"
        return f"{octaves} octaves"
    base = names.get(remainder, f"{remainder} semitones")
    return f"{base} ({octaves} octave{'s' if octaves > 1 else ''})"