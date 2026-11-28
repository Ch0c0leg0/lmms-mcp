"""Automation helpers."""

from __future__ import annotations

from typing import Any

from lxml import etree

from ..core.errors import ValidationError
from ..project.engine import ProjectEngine


def _master_automation_track(engine: ProjectEngine):
    for t in engine.document.root.findall("song/track"):
        if t.get("type") == "6":
            return t
    # create one as a direct child of <song>, like LMMS does for hidden automation tracks
    song = engine.document.root.find("song")
    if song is None:
        raise ValidationError("Project has no song element")
    track = etree.Element("track", {"solo": "0", "type": "6", "muted": "0", "name": "Automation track"})
    etree.SubElement(track, "automationtrack")
    song.append(track)
    return track


def create_automation_pattern(engine: ProjectEngine, name: str = "", pos: int = 0, length: int = 192, points: list[dict] | None = None) -> None:
    track = _master_automation_track(engine)
    pat = etree.Element("automationpattern", {"pos": str(pos), "prog": "0", "tens": "1", "mute": "0", "len": str(length), "name": name, "off": "0", "autoresize": "1"})
    for pt in points or []:
        time_el = etree.SubElement(pat, "time", {
            "pos": str(pt.get("pos", 0)),
            "value": str(pt.get("value", 0)),
            "outValue": str(pt.get("outValue", pt.get("value", 0))),
            "inTan": str(pt.get("inTan", 0)),
            "outTan": str(pt.get("outTan", 0)),
            "lockedTan": str(pt.get("lockedTan", 0)),
        })
    track.append(pat)


def get_automation_patterns(engine: ProjectEngine) -> list[dict]:
    result = []
    for index, pat in enumerate(engine.document.root.findall(".//automationpattern")):
        points = [dict(t.attrib) for t in pat.findall("time")]
        result.append({"index": index, "attributes": dict(pat.attrib), "points": points})
    return result


def _patterns(engine: ProjectEngine) -> list:
    return engine.document.root.findall(".//automationpattern")


def _pattern_at(engine: ProjectEngine, pattern_index: int):
    patterns = _patterns(engine)
    if pattern_index < 0 or pattern_index >= len(patterns):
        raise ValidationError(f"Automation pattern index {pattern_index} out of range (have {len(patterns)})")
    return patterns[pattern_index]


def _points(pattern):
    return pattern.findall("time")


def set_automation_pattern(engine: ProjectEngine, pattern_index: int, updates: dict[str, Any]) -> dict[str, Any]:
    """Update pattern metadata, including the controlled object id."""
    pattern = _pattern_at(engine, pattern_index)
    allowed = {"name", "pos", "len", "mute", "prog", "tens", "off", "autoresize", "object"}
    for key, value in updates.items():
        if key == "object":
            object_el = pattern.find("object")
            if object_el is None:
                object_el = etree.SubElement(pattern, "object", {"id": str(value)})
            else:
                object_el.set("id", str(value))
            continue
        if key not in allowed:
            raise ValidationError(f"Unknown automation pattern property: {key}")
        if key in {"pos", "len"} and int(value) < 0:
            raise ValidationError(f"{key} must be non-negative")
        pattern.set(key, str(value))
    attributes = dict(pattern.attrib)
    object_el = pattern.find("object")
    if object_el is not None:
        attributes["object_id"] = object_el.get("id")
    return {"index": pattern_index, "attributes": attributes}


def add_point(engine: ProjectEngine, pattern_index: int, pos: int, value: float, **extra: Any) -> dict[str, Any]:
    pattern = _pattern_at(engine, pattern_index)
    if pos < 0:
        raise ValidationError("Automation point pos must be non-negative")
    attrib = {
        "pos": str(pos),
        "value": str(value),
        "outValue": str(extra.pop("outValue", value)),
        "inTan": str(extra.pop("inTan", 0)),
        "outTan": str(extra.pop("outTan", 0)),
        "lockedTan": str(extra.pop("lockedTan", 0)),
    }
    for key, item in extra.items():
        attrib[key] = str(item)
    point = etree.Element("time", attrib)
    points = _points(pattern)
    for index, existing in enumerate(points):
        if int(existing.get("pos", "0")) > pos:
            pattern.insert(list(pattern).index(existing), point)
            break
    else:
        pattern.append(point)
    return {"index": _points(pattern).index(point), **dict(point.attrib)}


def set_point(engine: ProjectEngine, pattern_index: int, point_index: int, updates: dict[str, Any]) -> dict[str, Any]:
    pattern = _pattern_at(engine, pattern_index)
    points = _points(pattern)
    if point_index < 0 or point_index >= len(points):
        raise ValidationError(f"Automation point index {point_index} out of range (have {len(points)})")
    point = points[point_index]
    for key, value in updates.items():
        if key in {"pos", "value", "outValue", "inTan", "outTan", "lockedTan"} or key.replace("_", "") in {
            "pos", "value", "outvalue", "intan", "outtan", "lockedtan"
        }:
            normalized = {"outvalue": "outValue", "intan": "inTan", "outtan": "outTan", "lockedtan": "lockedTan"}.get(
                key.replace("_", ""), key
            )
            point.set(normalized, str(value))
        else:
            raise ValidationError(f"Unknown automation point property: {key}")
    return dict(point.attrib)


def remove_point(engine: ProjectEngine, pattern_index: int, point_index: int) -> bool:
    pattern = _pattern_at(engine, pattern_index)
    points = _points(pattern)
    if point_index < 0 or point_index >= len(points):
        raise ValidationError(f"Automation point index {point_index} out of range (have {len(points)})")
    pattern.remove(points[point_index])
    return True


def clear_points(engine: ProjectEngine, pattern_index: int) -> int:
    pattern = _pattern_at(engine, pattern_index)
    count = len(_points(pattern))
    for point in _points(pattern):
        pattern.remove(point)
    return count


def remove_automation_pattern(engine: ProjectEngine, pattern_index: int) -> bool:
    pattern = _pattern_at(engine, pattern_index)
    parent = pattern.getparent()
    parent.remove(pattern)
    return True