"""Standard MIDI File export from LMMS projects.

LMMS 1.2.2 can import MIDI but its CLI cannot export it. This module writes a
Type 1 SMF directly from project notes so the MCP can offer the missing
feature without depending on GUI automation.
"""

from __future__ import annotations

import struct
from pathlib import Path
from typing import Any

from lxml import etree

from ..core.errors import ValidationError
from ..music import notes as note_ops
from ..music import tracks as track_ops
from .engine import ProjectEngine
from .formats import ProjectDocument, ProjectFormat, save_document

PPQ = 48  # LMMS uses 48 ticks per quarter note in every time signature.


def _vlq(value: int) -> bytes:
    if value < 0:
        return b"\x00"
    result = [value & 0x7F]
    value >>= 7
    while value:
        result.append((value & 0x7F) | 0x80)
        value >>= 7
    return bytes(reversed(result))


def _meta(kind: int, payload: bytes) -> bytes:
    return b"\xFF" + bytes([kind]) + _vlq(len(payload)) + payload


def _build_track(events: list[tuple[int, int, bytes]], end_tick: int) -> bytes:
    events.sort(key=lambda item: (item[0], item[1]))
    chunks: list[bytes] = []
    last_tick = 0
    for tick, _order, payload in events:
        chunks.append(_vlq(tick - last_tick) + payload)
        last_tick = tick
    chunks.append(_vlq(max(0, end_tick - last_tick)) + _meta(47, b""))
    data = b"".join(chunks)
    return b"MTrk" + struct.pack(">I", len(data)) + data


def export_midi(
    engine: ProjectEngine,
    output_path: str | Path,
    *,
    track_names: list[str] | None = None,
) -> dict[str, Any]:
    head = engine.document.root.find("head")
    numerator = int(head.get("timesig_numerator", "4") or 4) if head is not None else 4
    denominator = int(head.get("timesig_denominator", "4") or 4) if head is not None else 4
    bpm = float(head.get("bpm", "120") or 120) if head is not None else 120.0
    microseconds = int(round(60_000_000 / bpm)) if bpm > 0 else 500_000

    container = engine._song_container()
    tracks: list[tuple[str, list]] = []
    if container is not None:
        for track in container.findall("track"):
            name = track.get("name", "")
            if track_names is not None and name not in track_names:
                continue
            patterns = track.findall("pattern")
            if not patterns:
                continue
            notes = [dict(n.attrib) for pattern in patterns for n in pattern.findall("note")]
            if notes:
                tracks.append((name, notes))

    end_tick = max(
        [int(n.get("pos", "0")) + max(1, int(n.get("len", "48"))) for _name, notes in tracks for n in notes]
        or [0]
    )

    denominator_exponent = denominator.bit_length() - 1 if denominator and (denominator & (denominator - 1)) == 0 else 2
    tempo_events: list[tuple[int, int, bytes]] = [
        (0, 0, _meta(81, struct.pack(">I", microseconds)[1:])),
        (0, 1, _meta(88, bytes([max(1, min(255, numerator)), max(0, min(255, denominator_exponent)), 24, 8]))),
    ]
    tempo_track = _build_track(tempo_events, end_tick)

    midi_tracks = [tempo_track]
    exported_notes = 0
    for name, notes in tracks:
        events: list[tuple[int, int, bytes]] = []
        encoded_name = name.encode("utf-8")[:255]
        events.append((0, 0, _meta(3, encoded_name)))
        channel = 0
        instrument_track = None
        for candidate in container.findall("track"):
            if candidate.get("name") == name:
                instrument_track = candidate.find("instrumenttrack")
                break
        if instrument_track is not None:
            midi_port = instrument_track.find("midiport")
            if midi_port is not None:
                try:
                    channel = max(0, min(15, int(midi_port.get("outputchannel", "1")) - 1))
                except ValueError:
                    channel = 0
                try:
                    program = max(0, min(127, int(midi_port.get("outputprogram", "1")) - 1))
                    events.append((0, 1, bytes([0xC0 | channel, program])))
                except ValueError:
                    pass
        for note in notes:
            try:
                start = max(0, int(note.get("pos", "0")))
                length = max(1, int(note.get("len", "48")))
                key = max(0, min(127, int(note.get("key", "60"))))
                velocity = max(1, min(127, int(round(int(note.get("vol", "100")) * 127 / 100))))
            except ValueError:
                continue
            events.append((start, 2, bytes([0x90 | channel, key, velocity])))
            events.append((start + length, 3, bytes([0x80 | channel, key, 0])))
            exported_notes += 1
        midi_tracks.append(_build_track(events, end_tick))

    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(midi_tracks), PPQ)
    destination = Path(output_path).expanduser().resolve(strict=False)
    if destination.suffix.lower() != ".mid":
        raise ValidationError("MIDI output must use the .mid extension")
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(header + b"".join(midi_tracks))
    return {
        "output": str(destination),
        "tracks": len(tracks),
        "notes": exported_notes,
        "ticks": end_tick,
        "ppq": PPQ,
        "tempo_bpm": bpm,
        "time_signature": f"{numerator}/{denominator}",
        "size_bytes": destination.stat().st_size,
    }


def _read_vlq(data: bytes, offset: int) -> tuple[int, int]:
    value = 0
    while offset < len(data):
        byte = data[offset]
        offset += 1
        value = (value << 7) | (byte & 0x7F)
        if not byte & 0x80:
            return value, offset
    raise ValidationError("Truncated MIDI variable-length value")


def _parse_smf(data: bytes) -> tuple[int, list[list[tuple[int, str, int, int, int | None, bytes]]]]:
    if len(data) < 14 or data[:4] != b"MThd":
        raise ValidationError("Not a Standard MIDI File (missing MThd)")
    header_length = struct.unpack(">I", data[4:8])[0]
    if header_length < 6:
        raise ValidationError("Invalid MIDI header length")
    _fmt, track_count, division = struct.unpack(">HHH", data[8:14])
    if division & 0x8000:
        raise ValidationError("SMPTE MIDI division is not supported")
    if track_count == 0:
        raise ValidationError("MIDI file has no tracks")

    offset = 8 + header_length
    parsed: list[list[tuple[int, str, int, int, int | None, bytes]]] = []
    for _ in range(track_count):
        if data[offset : offset + 4] != b"MTrk":
            raise ValidationError("Malformed MIDI track chunk")
        length = struct.unpack(">I", data[offset + 4 : offset + 8])[0]
        end = offset + 8 + length
        if end > len(data):
            raise ValidationError("Truncated MIDI track chunk")
        cursor = offset + 8
        tick = 0
        running_status: int | None = None
        events: list[tuple[int, str, int, int, int | None, bytes]] = []
        while cursor < end:
            delta, cursor = _read_vlq(data, cursor)
            tick += delta
            if cursor >= end:
                raise ValidationError("Truncated MIDI event")
            status = data[cursor]
            if status == 0xFF:
                cursor += 1
                if cursor >= end:
                    raise ValidationError("Truncated MIDI meta event")
                meta_type = data[cursor]
                cursor += 1
                size, cursor = _read_vlq(data, cursor)
                payload = data[cursor : cursor + size]
                cursor += size
                events.append((tick, "meta", meta_type, 0, None, payload))
                continue
            if status in (0xF0, 0xF7):
                cursor += 1
                size, cursor = _read_vlq(data, cursor)
                cursor += size
                continue
            if status & 0x80:
                running_status = status
                cursor += 1
            elif running_status is not None:
                status = running_status
            else:
                raise ValidationError("MIDI running status without a preceding status byte")
            kind = status & 0xF0
            if kind in (0x80, 0x90, 0xA0, 0xB0, 0xE0):
                if cursor + 2 > end:
                    raise ValidationError("Truncated MIDI channel event")
                data1, data2 = data[cursor], data[cursor + 1]
                cursor += 2
                events.append((tick, "channel", status, data1, data2, b""))
            elif kind in (0xC0, 0xD0):
                if cursor + 1 > end:
                    raise ValidationError("Truncated MIDI channel event")
                data1 = data[cursor]
                cursor += 1
                events.append((tick, "channel", status, data1, None, b""))
            else:
                raise ValidationError(f"Unsupported MIDI status byte: 0x{status:02X}")
        parsed.append(events)
        offset = end
    return division, parsed


def _notes_from_events(events: list[tuple[int, str, int, int, int | None, bytes]]) -> list[dict[str, int]]:
    active: dict[tuple[int, int], tuple[int, int]] = {}
    notes: list[dict[str, int]] = []
    last_tick = max((event[0] for event in events), default=0)
    for tick, kind, status, data1, data2, _payload in events:
        if kind == "meta":
            continue
        channel = status & 0x0F
        message = status & 0xF0
        if message == 0x90 and data2 is not None:
            key, velocity = data1, data2
            if velocity == 0:
                start = active.pop((channel, key), None)
                if start is not None:
                    notes.append({"key": key, "pos": start[0], "len": max(1, tick - start[0]), "vol": start[1]})
            else:
                active[(channel, key)] = (tick, velocity)
        elif message == 0x80:
            start = active.pop((channel, data1), None)
            if start is not None:
                notes.append({"key": data1, "pos": start[0], "len": max(1, tick - start[0]), "vol": start[1]})
    for (channel, key), (start, velocity) in active.items():
        notes.append({"key": key, "pos": start, "len": max(1, last_tick - start), "vol": velocity})
    notes.sort(key=lambda note: (note["pos"], note["key"]))
    return notes


def import_midi(input_path: str | Path, output_path: str | Path | None = None) -> dict[str, Any]:
    """Import a Standard MIDI File into a new LMMS project.

    LMMS 1.2.2's CLI import opens a modal soundfont dialog and hangs when run
    headlessly, so the conversion is implemented here instead.
    """
    source = Path(input_path).expanduser().resolve(strict=False)
    if not source.is_file():
        raise ValidationError(f"MIDI file not found: {input_path}")
    destination = Path(output_path).expanduser().resolve(strict=False) if output_path else source.with_suffix(".mmpz")
    if destination.suffix.lower() not in {".mmp", ".mmpz"}:
        raise ValidationError("MIDI import output must be a .mmp or .mmpz project")
    destination.parent.mkdir(parents=True, exist_ok=True)

    division, tracks = _parse_smf(source.read_bytes())
    ratio = PPQ / division
    tempo = 120.0
    numerator, denominator = 4, 4
    imported_notes = 0
    imported_tracks = 0

    root = etree.Element(
        "lmms-project",
        {"creator": "LMMS", "type": "song", "version": "1.0", "creatorversion": "1.2.2"},
    )
    head = etree.SubElement(
        root,
        "head",
        {
            "bpm": "120",
            "mastervol": "100",
            "masterpitch": "0",
            "timesig_numerator": "4",
            "timesig_denominator": "4",
        },
    )
    song = etree.SubElement(root, "song")
    etree.SubElement(song, "trackcontainer", {"type": "song"})

    fmt = ProjectFormat.MMPZ if destination.suffix.lower() == ".mmpz" else ProjectFormat.MMP
    doc = ProjectDocument(
        path=destination,
        format=fmt,
        raw_bytes=b"",
        xml_bytes=b"",
        tree=etree.ElementTree(root),
        root=root,
        sha256="",
    )
    save_document(doc, destination, create_backup=False)
    engine = ProjectEngine.load(destination)

    for index, events in enumerate(tracks):
        name = f"MIDI track {index + 1}"
        for tick, kind, meta_type, _data1, _data2, payload in events:
            if kind != "meta":
                continue
            if meta_type == 3:
                name = payload.decode("utf-8", errors="replace")[:80] or name
            elif meta_type == 81 and len(payload) == 3:
                microseconds = int.from_bytes(payload, "big")
                if microseconds > 0:
                    tempo = 60_000_000 / microseconds
            elif meta_type == 88 and len(payload) >= 2:
                numerator = max(1, min(255, payload[0]))
                denominator = 2 ** min(8, payload[1])

        notes = [
            {
                "key": note["key"],
                "pos": max(0, round(note["pos"] * ratio)),
                "len": max(1, round(note["len"] * ratio)),
                "vol": max(1, min(127, note["vol"])),
            }
            for note in _notes_from_events(events)
        ]
        if not notes:
            continue
        track_index = track_ops.add_instrument_track(engine, name, "tripleoscillator")
        span = max(note["pos"] + note["len"] for note in notes)
        steps = max(16, int((span + PPQ - 1) // PPQ))
        pattern_index = note_ops.create_pattern(engine, track_index, steps=steps)
        note_ops.add_notes(engine, track_index, pattern_index, notes)
        imported_notes += len(notes)
        imported_tracks += 1

    engine.set_project_settings(
        bpm=f"{tempo:g}",
        timesig_numerator=str(numerator),
        timesig_denominator=str(denominator),
    )
    engine.save()
    return {
        "output": str(destination),
        "tracks": imported_tracks,
        "notes": imported_notes,
        "tempo_bpm": round(tempo, 3),
        "time_signature": f"{numerator}/{denominator}",
        "implementation": "built-in Standard MIDI File reader",
    }
