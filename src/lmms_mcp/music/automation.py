"""Automation helpers."""

from __future__ import annotations

from lxml import etree

from ..project.engine import ProjectEngine


def _master_automation_track(engine: ProjectEngine):
    for t in engine.document.root.findall("song/track"):
        if t.get("type") == "6":
            return t
    # create one
    container = engine._song_container()
    if container is None:
        raise ValueError("No song container")
    track = etree.Element("track", {"solo": "0", "type": "6", "muted": "0", "name": "Automation track"})
    at = etree.SubElement(track, "automationtrack")
    container.append(track)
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
    for pat in engine.document.root.findall(".//automationpattern"):
        points = [dict(t.attrib) for t in pat.findall("time")]
        result.append({"attributes": dict(pat.attrib), "points": points})
    return result