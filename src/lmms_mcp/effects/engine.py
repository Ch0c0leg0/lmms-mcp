"""Effect-chain manipulation via project XML.

All mutating operations use the same target resolution as :func:`list_effects`,
so the ``index`` returned by a listing can be passed directly to
``remove_effect`` / ``set_effect_parameters``. Targets may be a track name or
index, or ``mixer:<channel name>`` for a mixer channel.
"""

from __future__ import annotations

from typing import Any

from lxml import etree

from ..core.errors import ValidationError
from ..core.xmlparams import apply_params, element_map
from ..project.engine import ProjectEngine

# Friendly aliases for commonly tweaked effects.
EFFECT_ALIASES: dict[str, dict[str, str]] = {
    "delay": {"time": "DelayTimeSamples", "feedback": "FeebackAmount", "mix": "OutGain"},
    "flanger": {"time": "DelayTimeSamples", "feedback": "Feedback", "mix": "OutGain"},
    "bassbooster": {"frequency": "freq", "gain": "gain", "ratio": "ratio"},
    "reverbsc": {"size": "size", "color": "color", "gain": "output_gain"},
}


def _all_tracks(engine: ProjectEngine) -> list:
    container = engine._song_container()
    if container is None:
        return []
    tracks = list(container.findall("track"))
    # Flatten nested Beat+Bassline tracks without mutating the list being iterated.
    for track in list(tracks):
        nested = track.find("bbtrack/trackcontainer")
        if nested is not None:
            tracks.extend(nested.findall("track"))
    return tracks


def _resolve_target(engine: ProjectEngine, selector: Any, *, create: bool = False) -> dict[str, Any]:
    if selector is None:
        raise ValidationError("An effect target is required (track name/index or 'mixer:<channel>')")

    if isinstance(selector, str) and selector.startswith("mixer:"):
        name = selector.split(":", 1)[1]
        mixer = engine.document.root.find("song/fxmixer")
        if mixer is None:
            raise ValidationError("Project has no FX mixer")
        channels = mixer.findall("fxchannel")
        channel = None
        for index, candidate in enumerate(channels):
            if candidate.get("name") == name or str(index) == name:
                channel = candidate
                break
        if channel is None:
            raise ValidationError(f"Mixer channel not found: {name}")
        fx = channel.find("fxchain")
        if fx is None and create:
            fx = etree.SubElement(channel, "fxchain", {"numofeffects": "0", "enabled": "0"})
        return {
            "kind": "mixer",
            "name": channel.get("name", ""),
            "selector": f"mixer:{channel.get('name', name)}",
            "element": channel,
            "fxchain": fx,
        }

    track = engine.get_track(selector)
    if track is None:
        raise ValidationError(f"Track not found: {selector}")
    fx = track.find(".//fxchain")
    if fx is None and create:
        instrument = track.find("instrumenttrack")
        parent = instrument if instrument is not None else track
        fx = etree.SubElement(parent, "fxchain", {"numofeffects": "0", "enabled": "0"})
    return {
        "kind": "track",
        "name": track.get("name", ""),
        "selector": selector,
        "element": track,
        "fxchain": fx,
    }


def _effect_entries(target: dict[str, Any], chain_index: int = 0) -> list[dict[str, Any]]:
    fx = target["fxchain"]
    if fx is None:
        return []
    return [
        {
            "target": target["selector"],
            "target_type": target["kind"],
            "target_name": target["name"],
            "chain_index": chain_index,
            "index": index,
            "name": effect.get("name", ""),
            "params": dict(effect.attrib),
            "xml": element_map(effect),
        }
        for index, effect in enumerate(fx.findall("effect"))
    ]


def list_effects(engine: ProjectEngine, track_selector: Any | None = None) -> list[dict[str, Any]]:
    """List effects with indices that the mutation tools understand."""
    if track_selector is not None:
        return _effect_entries(_resolve_target(engine, track_selector))

    result: list[dict[str, Any]] = []
    for track in _all_tracks(engine):
        target = {
            "kind": "track",
            "name": track.get("name", ""),
            "selector": track.get("name", ""),
            "fxchain": track.find(".//fxchain"),
        }
        result.extend(_effect_entries(target))
    mixer = engine.document.root.find("song/fxmixer")
    if mixer is not None:
        for channel in mixer.findall("fxchannel"):
            target = {
                "kind": "mixer",
                "name": channel.get("name", ""),
                "selector": f"mixer:{channel.get('name', '')}",
                "fxchain": channel.find("fxchain"),
            }
            result.extend(_effect_entries(target))
    return result


def _sync_chain(fx) -> None:
    effects = fx.findall("effect")
    fx.set("numofeffects", str(len(effects)))
    fx.set("enabled", "1" if effects else "0")


def add_effect(
    engine: ProjectEngine,
    track_selector: Any,
    effect_name: str,
    params: dict[str, Any] | None = None,
    position: int | None = None,
) -> dict[str, Any]:
    target = _resolve_target(engine, track_selector, create=True)
    fx = target["fxchain"]
    effect = etree.Element("effect", {"name": effect_name})
    apply_params(effect, params or {}, EFFECT_ALIASES.get(effect_name.lower()))
    effects = fx.findall("effect")
    if position is None or position < 0 or position >= len(effects):
        fx.append(effect)
        index = len(effects)
    else:
        fx.insert(position, effect)
        index = position
    _sync_chain(fx)
    return {"target": target["selector"], "index": index, "name": effect_name}


def _effect_at(engine: ProjectEngine, track_selector: Any, index: int):
    target = _resolve_target(engine, track_selector)
    fx = target["fxchain"]
    if fx is None:
        raise ValidationError(f"No effect chain on target {track_selector!r}")
    effects = fx.findall("effect")
    if index < 0 or index >= len(effects):
        raise ValidationError(f"Effect index {index} out of range (have {len(effects)})")
    return target, fx, effects, effects[index]


def remove_effect(engine: ProjectEngine, track_selector: Any, index: int) -> dict[str, Any]:
    target, fx, _effects, effect = _effect_at(engine, track_selector, index)
    name = effect.get("name", "")
    fx.remove(effect)
    _sync_chain(fx)
    return {"target": target["selector"], "index": index, "name": name}


def set_effect_parameters(engine: ProjectEngine, track_selector: Any, index: int, params: dict[str, Any]) -> dict[str, Any]:
    _target, _fx, _effects, effect = _effect_at(engine, track_selector, index)
    applied = apply_params(effect, params, EFFECT_ALIASES.get(effect.get("name", "").lower()))
    return {"index": index, "params": dict(params), "applied": applied, "name": effect.get("name", "")}


def move_effect(engine: ProjectEngine, track_selector: Any, index: int, position: int) -> dict[str, Any]:
    """Move an effect to another position inside the same chain."""
    target, fx, effects, effect = _effect_at(engine, track_selector, index)
    if position < 0 or position >= len(effects):
        raise ValidationError(f"Target position {position} out of range (have {len(effects)})")
    fx.remove(effect)
    fx.insert(position, effect)
    _sync_chain(fx)
    return {"target": target["selector"], "from": index, "to": position}


def clear_effects(engine: ProjectEngine, track_selector: Any) -> int:
    """Remove every effect from a target chain."""
    target = _resolve_target(engine, track_selector)
    fx = target["fxchain"]
    if fx is None:
        return 0
    count = len(fx.findall("effect"))
    for effect in fx.findall("effect"):
        fx.remove(effect)
    _sync_chain(fx)
    return count


def enable_effects(engine: ProjectEngine, track_selector: Any, enabled: bool) -> bool:
    """Enable or bypass a whole effect chain."""
    target = _resolve_target(engine, track_selector)
    fx = target["fxchain"]
    if fx is None:
        raise ValidationError(f"No effect chain on target {track_selector!r}")
    fx.set("enabled", "1" if enabled else "0")
    return enabled
