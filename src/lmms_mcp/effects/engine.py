"""Effect chain manipulation via project XML."""

from __future__ import annotations

from lxml import etree

from ..project.engine import ProjectEngine


def _track(engine: ProjectEngine, selector):
    t = engine.get_track(selector)
    if t is None:
        raise ValueError(f"Track not found: {selector}")
    return t


def list_effects(engine: ProjectEngine, track_selector=None) -> list[dict]:
    result = []
    if track_selector is not None:
        track = _track(engine, track_selector)
        for fx in track.findall(".//fxchain"):
            for eff in fx.findall("effect"):
                result.append({"track": track.get("name"), "params": dict(eff.attrib)})
    else:
        container = engine._song_container()
        if container is not None:
            candidates = list(container.findall("track"))
            for t in candidates:
                nested = t.find("bbtrack/trackcontainer")
                if nested is not None:
                    candidates.extend(nested.findall("track"))
            for track in candidates:
                for fx in track.findall(".//fxchain"):
                    for eff in fx.findall("effect"):
                        result.append({"track": track.get("name"), "params": dict(eff.attrib)})
    # mixer channels
    mixer = engine.document.root.find("song/fxmixer")
    if mixer is not None:
        for ch in mixer.findall("fxchannel"):
            fx = ch.find("fxchain")
            if fx is not None:
                for eff in fx.findall("effect"):
                    result.append({"mixer_channel": ch.get("name"), "params": dict(eff.attrib)})
    return result


def add_effect(engine: ProjectEngine, track_selector, effect_name: str, params: dict | None = None, position: int | None = None) -> None:
    track = _track(engine, track_selector)
    fx = track.find(".//fxchain")
    if fx is None:
        # create under instrumenttrack if present, else under track
        it = track.find("instrumenttrack")
        if it is not None:
            fx = etree.SubElement(it, "fxchain", {"numofeffects": "0", "enabled": "0"})
        else:
            fx = etree.SubElement(track, "fxchain", {"numofeffects": "0", "enabled": "0"})
    eff = etree.Element("effect", {"name": effect_name})
    if params:
        for k, v in params.items():
            eff.set(k, str(v))
    # enable
    fx.set("enabled", "1")
    effects = fx.findall("effect")
    if position is None or position >= len(effects):
        fx.append(eff)
    else:
        fx.insert(position, eff)
    fx.set("numofeffects", str(len(fx.findall("effect"))))


def remove_effect(engine: ProjectEngine, track_selector, index: int) -> None:
    track = _track(engine, track_selector)
    fx = track.find(".//fxchain")
    if fx is None:
        raise ValueError("No fxchain")
    effects = fx.findall("effect")
    if index < 0 or index >= len(effects):
        raise ValueError("Effect index out of range")
    fx.remove(effects[index])
    fx.set("numofeffects", str(len(fx.findall("effect"))))


def set_effect_parameters(engine: ProjectEngine, track_selector, effect_index: int, params: dict) -> None:
    track = _track(engine, track_selector)
    fx = track.find(".//fxchain")
    if fx is None:
        raise ValueError("No fxchain")
    effects = fx.findall("effect")
    if effect_index < 0 or effect_index >= len(effects):
        raise ValueError("Effect index out of range")
    eff = effects[effect_index]
    for k, v in params.items():
        eff.set(k, str(v))