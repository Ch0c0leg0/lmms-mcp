"""Generic instrument parameter access via project XML.

Works for every LMMS instrument, including plugins whose settings live in
nested elements (envelopes, arpeggiator, filter data).  Keys may be plain
plugin attributes, track-level names, or dotted paths such as
``eldata.elvol.att`` / ``arpeggiator.arptime``.
"""

from __future__ import annotations

from typing import Any

from ..core.xmlparams import descend, element_map
from ..project.engine import ProjectEngine

# Attributes belonging to <instrumenttrack> rather than to the plugin.
TRACK_LEVEL_PARAMS = {
    "vol", "pan", "pitch", "pitchrange", "basenote", "usemasterpitch", "fxch",
}

# Convenience aliases for the most common synth controls.
ALIASES: dict[str, dict[str, str]] = {
    "lb302": {
        "cutoff": "vcf_cut", "resonance": "vcf_res", "drive": "dist",
        "decay": "vcf_dec", "mod": "vcf_mod", "slide_time": "slide_dec",
    },
    "kicker": {
        "drive": "dist", "start_freq": "startfreq", "end_freq": "endfreq",
        "start_note": "startnote", "end_note": "endnote",
    },
    "tripleoscillator": {
        "volume1": "vol1", "volume2": "vol2", "volume3": "vol3",
        "pan1": "pan1", "pan2": "pan2", "pan3": "pan3",
        "detune1": "finel1", "detune2": "finel2", "detune3": "finel3",
        "wave1": "wavetype1", "wave2": "wavetype2", "wave3": "wavetype3",
    },
}


def _resolve(engine: ProjectEngine, track_selector):
    track = engine.get_track(track_selector)
    if track is None:
        raise ValueError(f"Track not found: {track_selector}")
    it = track.find("instrumenttrack")
    if it is None:
        raise ValueError("Track has no instrument")
    inst = it.find("instrument")
    if inst is None:
        raise ValueError("No instrument element")
    name = inst.get("name", "")
    child = inst.find(name)
    return track, it, inst, child if child is not None else inst, name


def get_instrument_parameters(engine: ProjectEngine, track_selector) -> dict:
    track, it, _inst, plugin, name = _resolve(engine, track_selector)
    result: dict[str, Any] = {"name": name}
    result["params"] = dict(plugin.attrib)
    result["track_params"] = dict(it.attrib)
    result["sections"] = {
        child.tag: element_map(child)
        for child in it
        if child.tag not in ("instrument",) and (len(child) or child.attrib)
    }
    result["track"] = {"name": track.get("name"), "muted": track.get("muted"), "solo": track.get("solo")}
    return result


def set_instrument_parameters(engine: ProjectEngine, track_selector, params: dict) -> None:
    track, it, inst, plugin, name = _resolve(engine, track_selector)
    aliases = ALIASES.get(name.lower(), {})
    for key, value in params.items():
        resolved = aliases.get(key, key)
        if "." in resolved:
            parts = [part for part in resolved.split(".") if part]
            if not parts:
                continue
            if parts[0] == "instrument":
                target, parts = inst, parts[1:]
            elif parts[0] == "track":
                target, parts = track, parts[1:]
            else:
                target = it
            if parts:
                descend(target, parts[:-1]).set(parts[-1], str(value))
        elif resolved in TRACK_LEVEL_PARAMS:
            it.set(resolved, str(value))
        elif resolved in ("name", "muted", "solo"):
            track.set(resolved, str(value))
        else:
            plugin.set(resolved, str(value))
