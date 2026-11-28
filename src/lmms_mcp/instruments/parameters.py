"""Generic instrument parameter access via project XML."""

from __future__ import annotations

from ..project.engine import ProjectEngine


def get_instrument_parameters(engine: ProjectEngine, track_selector) -> dict:
    track = engine.get_track(track_selector)
    if track is None:
        raise ValueError(f"Track not found: {track_selector}")
    it = track.find("instrumenttrack")
    if it is None:
        raise ValueError("Track has no instrument")
    inst = it.find("instrument")
    if inst is None:
        return {}
    result = {"name": inst.get("name")}
    # child element with same name holds params
    child = inst.find(inst.get("name", ""))
    if child is not None:
        result["params"] = dict(child.attrib)
    else:
        result["params"] = dict(inst.attrib)
        result["params"].pop("name", None)
    result["track_params"] = dict(it.attrib)
    return result


def set_instrument_parameters(engine: ProjectEngine, track_selector, params: dict) -> None:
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
    target = child if child is not None else inst
    for k, v in params.items():
        target.set(k, str(v))
    # track-level params
    for k in ("vol", "pan", "pitch", "fxch", "basenote"):
        if k in params:
            it.set(k, str(params[k]))