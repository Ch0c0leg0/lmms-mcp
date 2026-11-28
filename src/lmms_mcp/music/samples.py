"""Sample tracks and sample clips (``sampletco``) in LMMS projects."""

from __future__ import annotations

from typing import Any

from lxml import etree

from ..core.errors import ValidationError
from ..project.engine import ProjectEngine


def _track(engine: ProjectEngine, selector: Any) -> tuple[Any, Any]:
    track = engine.get_track(selector)
    if track is None:
        raise ValidationError(f"Track not found: {selector}")
    sample_track = track.find("sampletrack")
    if sample_track is None:
        raise ValidationError(f"Track is not a sample track: {track.get('name', selector)}")
    return track, sample_track


def add_sample_track(
    engine: ProjectEngine,
    name: str,
    *,
    volume: float = 100.0,
    pan: float = 0.0,
    muted: bool = False,
    solo: bool = False,
) -> dict[str, Any]:
    container = engine._song_container()
    if container is None:
        raise ValidationError("Project has no song track container")
    track = etree.Element(
        "track",
        {
            "type": "2",
            "name": name,
            "muted": "1" if muted else "0",
            "solo": "1" if solo else "0",
        },
    )
    etree.SubElement(track, "sampletrack", {"vol": str(volume), "pan": str(pan)})
    container.append(track)
    return {"name": name, "type": "sample", "index": len(container.findall("track")) - 1}


def set_sample_track(
    engine: ProjectEngine,
    selector: Any,
    *,
    name: str | None = None,
    volume: float | None = None,
    pan: float | None = None,
    muted: bool | None = None,
    solo: bool | None = None,
) -> dict[str, Any]:
    track, sample_track = _track(engine, selector)
    if name is not None:
        track.set("name", name)
    if volume is not None:
        sample_track.set("vol", str(volume))
    if pan is not None:
        if not -100 <= pan <= 100:
            raise ValidationError("pan must be between -100 and 100")
        sample_track.set("pan", str(pan))
    if muted is not None:
        track.set("muted", "1" if muted else "0")
    if solo is not None:
        track.set("solo", "1" if solo else "0")
    return {"name": track.get("name"), "vol": sample_track.get("vol"), "pan": sample_track.get("pan")}


def list_clips(engine: ProjectEngine, selector: Any | None = None) -> list[dict[str, Any]]:
    if selector is not None:
        track, _sample_track = _track(engine, selector)
        tracks = [track]
    else:
        container = engine._song_container()
        tracks = [] if container is None else [t for t in container.findall("track") if t.find("sampletrack") is not None]
    result: list[dict[str, Any]] = []
    for track in tracks:
        for index, clip in enumerate(track.findall("sampletco")):
            info = dict(clip.attrib)
            info.update({"track": track.get("name", ""), "index": index, "embedded_data": bool(clip.get("data"))})
            info.pop("data", None)
            result.append(info)
    return result


def _clip_at(engine: ProjectEngine, selector: Any, clip_index: int):
    track, _sample_track = _track(engine, selector)
    clips = track.findall("sampletco")
    if clip_index < 0 or clip_index >= len(clips):
        raise ValidationError(f"Sample clip index {clip_index} out of range (have {len(clips)})")
    return track, clips[clip_index]


def add_clip(
    engine: ProjectEngine,
    selector: Any,
    src: str,
    *,
    position_ticks: int = 0,
    length_ticks: int | None = None,
    offset_ticks: int = 0,
    volume: float | None = None,
    reversed: bool = False,
    name: str | None = None,
) -> dict[str, Any]:
    if position_ticks < 0 or offset_ticks < 0:
        raise ValidationError("position_ticks and offset_ticks must be non-negative")
    track, sample_track = _track(engine, selector)
    attrib: dict[str, str] = {
        "pos": str(position_ticks),
        "len": str(length_ticks if length_ticks is not None else 192),
        "src": str(src),
        "off": str(offset_ticks),
    }
    if name is not None:
        attrib["name"] = name
    if reversed:
        attrib["reversed"] = "1"
    if volume is not None:
        attrib["vol"] = str(volume)
    clip = etree.SubElement(track, "sampletco", attrib)
    return {"track": track.get("name", ""), "index": len(track.findall("sampletco")) - 1, **dict(clip.attrib)}


_ALLOWED_CLIP_KEYS = {
    "src",
    "pos",
    "len",
    "off",
    "vol",
    "pan",
    "muted",
    "reversed",
    "looped",
    "sample_rate",
    "name",
    "color",
}


def set_clip(engine: ProjectEngine, selector: Any, clip_index: int, updates: dict[str, Any]) -> dict[str, Any]:
    _track, clip = _clip_at(engine, selector, clip_index)
    for key, value in updates.items():
        if key not in _ALLOWED_CLIP_KEYS:
            raise ValidationError(f"Unknown sample clip property: {key}")
        if key in {"pos", "off", "len"} and int(value) < 0:
            raise ValidationError(f"{key} must be non-negative")
        clip.set(key, str(value))
    return dict(clip.attrib)


def remove_clip(engine: ProjectEngine, selector: Any, clip_index: int) -> bool:
    track, clip = _clip_at(engine, selector, clip_index)
    track.remove(clip)
    return True
