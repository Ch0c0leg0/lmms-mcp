"""Track management operations."""

from __future__ import annotations

from lxml import etree

from ..project.engine import ProjectEngine


def _song_container(engine: ProjectEngine):
    return engine._song_container()


def add_instrument_track(engine: ProjectEngine, name: str, instrument: str = "tripleoscillator") -> int:
    container = _song_container(engine)
    if container is None:
        raise ValueError("No song container")
    track = etree.Element("track", {"solo": "0", "type": "0", "muted": "0", "name": name})
    it = etree.SubElement(track, "instrumenttrack", {"basenote": "57", "pitchrange": "1", "usemasterpitch": "1", "vol": "100", "pitch": "0", "fxch": "0", "pan": "0"})
    inst = etree.SubElement(it, "instrument", {"name": instrument})
    # Create child element for instrument-specific parameters (empty; LMMS uses defaults)
    etree.SubElement(inst, instrument)
    eldata = etree.SubElement(it, "eldata", {"fwet": "0", "fcut": "14000", "fres": "0.5", "ftype": "0"})
    for sub in ("elvol", "elcut", "elres"):
        etree.SubElement(eldata, sub, {"lamt": "0", "lspd_numerator": "4", "userwavefile": "", "lpdel": "0", "dec": "0.5", "hold": "0.5", "amt": "0", "sustain": "0.5", "lspd_denominator": "4", "x100": "0", "att": "0", "lspd_syncmode": "0", "pdel": "0", "lshp": "0", "lspd": "0.1", "latt": "0", "rel": "0.1", "ctlenvamt": "0"})
    etree.SubElement(it, "chordcreator", {"chord": "0", "chord-enabled": "0", "chordrange": "1"})
    etree.SubElement(it, "arpeggiator", {"arptime_denominator": "4", "arp": "0", "arptime_numerator": "4", "arpdir": "0", "arptime_syncmode": "0", "arpmiss": "0", "arp-enabled": "0", "arptime": "200", "arpcycle": "0", "arpskip": "0", "arpgate": "100", "arpmode": "0", "arprange": "1"})
    etree.SubElement(it, "midiport", {"readable": "0", "inputchannel": "0", "basevelocity": "63", "fixedinputvelocity": "-1", "fixedoutputnote": "-1", "inputcontroller": "0", "outputchannel": "1", "outputcontroller": "0", "writable": "0", "outputprogram": "1", "fixedoutputvelocity": "-1"})
    etree.SubElement(it, "fxchain", {"numofeffects": "0", "enabled": "0"})
    container.append(track)
    return len(container.findall("track")) - 1


def remove_track(engine: ProjectEngine, selector) -> None:
    container = _song_container(engine)
    if container is None:
        raise ValueError("No song container")
    tracks = container.findall("track")
    if isinstance(selector, int):
        if selector < 0 or selector >= len(tracks):
            raise ValueError("Track index out of range")
        container.remove(tracks[selector])
    else:
        for t in tracks:
            if t.get("name") == selector:
                container.remove(t)
                return
        raise ValueError(f"Track not found: {selector}")


def set_track_settings(engine: ProjectEngine, selector, *, name=None, muted=None, solo=None, vol=None, pan=None, pitch=None) -> None:
    track = engine.get_track(selector)
    if track is None:
        raise ValueError(f"Track not found: {selector}")
    if name is not None:
        clean_name = str(name).strip()
        if not clean_name:
            raise ValueError("Track name cannot be empty")
        track.set("name", clean_name)
    if muted is not None:
        track.set("muted", "1" if str(muted).lower() not in {"0", "false", "none"} else "0")
    if solo is not None:
        track.set("solo", "1" if str(solo).lower() not in {"0", "false", "none"} else "0")
    # Instrument tracks keep level controls on <instrumenttrack>, while sample
    # tracks use <sampletrack>. Apply to every supported track-type element so
    # vol/pan changes work for both (and for nested tracks).
    changed = False
    for tag in ("instrumenttrack", "sampletrack"):
        for it in track.findall(tag):
            if vol is not None:
                it.set("vol", str(vol))
            if pan is not None:
                it.set("pan", str(pan))
            if pitch is not None and tag == "instrumenttrack":
                it.set("pitch", str(pitch))
            changed = True
    if not changed and any(v is not None for v in (vol, pan, pitch)):
        raise ValueError(f"Track has no supported settings element: {selector}")