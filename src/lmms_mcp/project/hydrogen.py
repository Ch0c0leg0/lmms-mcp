"""Hydrogen drum-pattern import into LMMS projects.

LMMS can import Hydrogen files through its GUI, but the CLI action requires a
running GUI and cannot be driven reliably headlessly. This module performs the
useful part of the conversion directly: patterns become instrument tracks and
Hydrogen note positions map to LMMS ticks (both use 48 ticks per beat).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from lxml import etree

from ..core.errors import ValidationError
from ..music import notes as note_ops
from ..music import tracks as track_ops
from .engine import ProjectEngine
from .formats import ProjectDocument, ProjectFormat, save_document


def _text(element, name: str, default: str | None = None) -> str | None:
    child = element.find(name)
    if child is not None and child.text:
        return child.text.strip()
    return element.get(name, default)


def _find_text(element, path: str, default: str | None = None) -> str | None:
    child = element.find(path)
    if child is not None and child.text:
        return child.text.strip()
    return default


def _midi_note(note_element: etree._Element) -> int | None:
    for key in ("midiNote", "midi", "note", "pitch"):
        raw = _text(note_element, key)
        if raw is None:
            continue
        try:
            value = int(float(raw))
        except ValueError:
            continue
        if 0 <= value <= 127:
            return value
    frequency = _text(note_element, "frequency")
    if frequency is None:
        return None
    try:
        hz = float(frequency)
    except ValueError:
        return None
    if hz <= 0:
        return None
    return max(0, min(127, round(69 + 12 * math.log2(hz / 440.0))))


def _velocity(note_element: etree._Element) -> int:
    raw = _text(note_element, "velocity", "100")
    try:
        value = float(raw)
    except ValueError:
        return 100
    if value <= 1.0:
        value *= 100
    return max(1, min(127, round(value)))


def import_hydrogen(input_path: str | Path, output_path: str | Path | None = None) -> dict[str, Any]:
    source = Path(input_path).expanduser().resolve(strict=False)
    if not source.is_file():
        raise ValidationError(f"Hydrogen file not found: {input_path}")
    destination = Path(output_path).expanduser().resolve(strict=False) if output_path else source.with_suffix(".mmpz")
    if destination.suffix.lower() not in {".mmp", ".mmpz"}:
        raise ValidationError("Hydrogen import output must be a .mmp or .mmpz project")
    destination.parent.mkdir(parents=True, exist_ok=True)

    try:
        root = etree.parse(str(source)).getroot()
    except etree.XMLSyntaxError as exc:
        raise ValidationError(f"Invalid Hydrogen file: {exc}") from exc

    tempo_raw = _find_text(root, ".//bpm", None) or _text(root, "bpm", "120") or "120"
    try:
        bpm = float(tempo_raw)
    except ValueError:
        bpm = 120.0
    if bpm <= 0:
        bpm = 120.0

    root_element = etree.Element(
        "lmms-project",
        {"creator": "LMMS", "type": "song", "version": "1.0", "creatorversion": "1.2.2"},
    )
    etree.SubElement(
        root_element,
        "head",
        {
            "bpm": f"{bpm:g}",
            "mastervol": "100",
            "masterpitch": "0",
            "timesig_numerator": "4",
            "timesig_denominator": "4",
        },
    )
    song = etree.SubElement(root_element, "song")
    etree.SubElement(song, "trackcontainer", {"type": "song"})

    fmt = ProjectFormat.MMPZ if destination.suffix.lower() == ".mmpz" else ProjectFormat.MMP
    doc = ProjectDocument(
        path=destination,
        format=fmt,
        raw_bytes=b"",
        xml_bytes=b"",
        tree=etree.ElementTree(root_element),
        root=root_element,
        sha256="",
    )
    save_document(doc, destination, create_backup=False)
    engine = ProjectEngine.load(destination)

    patterns = root.findall(".//patternlist/pattern") or root.findall(".//pattern")
    imported_tracks = 0
    imported_notes = 0
    for index, pattern in enumerate(patterns):
        name = _text(pattern, "name") or f"Hydrogen pattern {index + 1}"
        notes: list[dict[str, int]] = []
        for note_element in pattern.findall("note"):
            key = _midi_note(note_element)
            if key is None:
                continue
            position_raw = _text(note_element, "position", "0") or "0"
            try:
                position = max(0, int(float(position_raw)))
            except ValueError:
                position = 0
            length_raw = _text(note_element, "length", "24") or "24"
            try:
                length = max(1, int(float(length_raw)))
            except ValueError:
                length = 24
            notes.append({"key": key, "pos": position, "len": length, "vol": _velocity(note_element)})
        if not notes:
            continue
        track_index = track_ops.add_instrument_track(engine, name[:80], "tripleoscillator")
        span = max(note["pos"] + note["len"] for note in notes)
        steps = max(16, int((span + 47) // 48))
        pattern_index = note_ops.create_pattern(engine, track_index, steps=steps)
        note_ops.add_notes(engine, track_index, pattern_index, notes)
        imported_tracks += 1
        imported_notes += len(notes)

    engine.save()
    return {
        "output": str(destination),
        "tracks": imported_tracks,
        "notes": imported_notes,
        "tempo_bpm": round(bpm, 3),
        "implementation": "built-in Hydrogen XML reader",
    }
