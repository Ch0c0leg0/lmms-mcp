"""FX mixer channel management for LMMS projects."""

from __future__ import annotations

from typing import Any

from lxml import etree

from ..core.errors import ValidationError
from ..project.engine import ProjectEngine


def _mixer(engine: ProjectEngine, *, create: bool = False):
    mixer = engine.document.root.find("song/fxmixer")
    if mixer is None and create:
        song = engine.document.root.find("song")
        if song is None:
            raise ValidationError("Project has no song element")
        mixer = etree.SubElement(song, "fxmixer", {"x": "5", "y": "310", "width": "543", "height": "333"})
    return mixer


def _channels(mixer) -> list:
    return [] if mixer is None else mixer.findall("fxchannel")


def _channel(mixer, selector: Any) -> tuple[int, Any]:
    channels = _channels(mixer)
    if isinstance(selector, int):
        for index, channel in enumerate(channels):
            if int(channel.get("num", "-1")) == selector:
                return index, channel
        raise ValidationError(f"Mixer channel number not found: {selector}")
    name = str(selector)
    for index, channel in enumerate(channels):
        if channel.get("name") == name:
            return index, channel
    raise ValidationError(f"Mixer channel not found: {name}")


def list_channels(engine: ProjectEngine) -> list[dict[str, Any]]:
    mixer = _mixer(engine)
    result = []
    for channel in _channels(mixer):
        sends = [
            {"channel": int(s.get("channel", "-1")), "amount": float(s.get("amount", "0"))}
            for s in channel.findall("send")
        ]
        fx = channel.find("fxchain")
        result.append(
            {
                "num": int(channel.get("num", "-1")),
                "name": channel.get("name", ""),
                "volume": float(channel.get("volume", "1")),
                "muted": channel.get("muted", "0") == "1",
                "soloed": channel.get("soloed", "0") == "1",
                "sends": sends,
                "effect_count": len(fx.findall("effect")) if fx is not None else 0,
            }
        )
    return result


def add_channel(
    engine: ProjectEngine,
    name: str,
    *,
    volume: float = 1.0,
    muted: bool = False,
    soloed: bool = False,
) -> dict[str, Any]:
    mixer = _mixer(engine, create=True)
    channels = _channels(mixer)
    numbers = [int(c.get("num", "0")) for c in channels]
    # The first channel in an empty mixer is the Master channel (num 0).
    number = max(numbers) + 1 if numbers else 0
    channel = etree.SubElement(
        mixer,
        "fxchannel",
        {
            "num": str(number),
            "name": name,
            "volume": str(volume),
            "muted": "1" if muted else "0",
            "soloed": "1" if soloed else "0",
        },
    )
    etree.SubElement(channel, "fxchain", {"enabled": "0", "numofeffects": "0"})
    return {"num": number, "name": name}


def _require_not_master(channel) -> None:
    if int(channel.get("num", "-1")) == 0 or channel.get("name") == "Master":
        raise ValidationError("The Master mixer channel cannot be removed")


def remove_channel(engine: ProjectEngine, selector: Any) -> dict[str, Any]:
    mixer = _mixer(engine)
    if mixer is None:
        raise ValidationError("Project has no FX mixer")
    index, channel = _channel(mixer, selector)
    _require_not_master(channel)
    removed_number = int(channel.get("num", "-1"))
    mixer.remove(channel)
    # Renumber remaining channels and update track routing / sends.
    for new_number, remaining in enumerate(_channels(mixer)):
        old_number = int(remaining.get("num", "-1"))
        remaining.set("num", str(new_number))
        for send in remaining.findall("send"):
            if int(send.get("channel", "-1")) == removed_number:
                remaining.remove(send)
            elif int(send.get("channel", "-1")) > removed_number:
                send.set("channel", str(int(send.get("channel")) - 1))
    for track in engine.document.root.findall(".//track"):
        instrument = track.find("instrumenttrack")
        target = instrument if instrument is not None else track.find("sampletrack")
        if target is None:
            continue
        for attribute in ("fxch", "mixch"):
            value = target.get(attribute)
            if value is None:
                continue
            try:
                number = int(value)
            except ValueError:
                continue
            if number == removed_number:
                target.set(attribute, "0")
            elif number > removed_number:
                target.set(attribute, str(number - 1))
    return {"removed": removed_number, "index": index}


def set_channel(
    engine: ProjectEngine,
    selector: Any,
    *,
    name: str | None = None,
    volume: float | None = None,
    muted: bool | None = None,
    soloed: bool | None = None,
) -> dict[str, Any]:
    mixer = _mixer(engine)
    _index, channel = _channel(mixer, selector)
    if name is not None:
        channel.set("name", name)
    if volume is not None:
        if volume < 0:
            raise ValidationError("volume must be non-negative")
        channel.set("volume", str(volume))
    if muted is not None:
        channel.set("muted", "1" if muted else "0")
    if soloed is not None:
        channel.set("soloed", "1" if soloed else "0")
    return dict(channel.attrib)


def set_send(engine: ProjectEngine, selector: Any, destination: Any, amount: float) -> dict[str, Any]:
    mixer = _mixer(engine)
    _index, channel = _channel(mixer, selector)
    destination_number = _channel(mixer, destination)[1].get("num")
    if not 0.0 <= amount <= 1.0:
        raise ValidationError("send amount must be between 0 and 1")
    send = None
    for candidate in channel.findall("send"):
        if int(candidate.get("channel", "-1")) == int(destination_number):
            send = candidate
            break
    if send is None:
        send = etree.SubElement(channel, "send", {"channel": str(destination_number), "amount": str(amount)})
    else:
        send.set("amount", str(amount))
    return {"from": channel.get("name"), "to": destination_number, "amount": amount}


def remove_send(engine: ProjectEngine, selector: Any, destination: Any) -> bool:
    mixer = _mixer(engine)
    _index, channel = _channel(mixer, selector)
    destination_number = int(_channel(mixer, destination)[1].get("num", "-1"))
    removed = False
    for send in channel.findall("send"):
        if int(send.get("channel", "-1")) == destination_number:
            channel.remove(send)
            removed = True
    return removed


def route_track(engine: ProjectEngine, track_selector: Any, channel_selector: Any) -> dict[str, Any]:
    mixer = _mixer(engine)
    channel_number = _channel(mixer, channel_selector)[1].get("num")
    track = engine.get_track(track_selector)
    if track is None:
        raise ValidationError(f"Track not found: {track_selector}")
    instrument = track.find("instrumenttrack")
    sample = track.find("sampletrack")
    target = instrument if instrument is not None else sample
    if target is None:
        raise ValidationError("Track has no routable instrument/sample node")
    target.set("fxch", str(channel_number))
    if sample is not None:
        target.set("mixch", str(channel_number))
    return {"track": track.get("name"), "channel": int(channel_number)}


def list_routing(engine: ProjectEngine) -> list[dict[str, Any]]:
    result = []
    for track in engine.document.root.findall(".//track"):
        instrument = track.find("instrumenttrack")
        sample = track.find("sampletrack")
        target = instrument if instrument is not None else sample
        if target is None:
            continue
        value = target.get("fxch", target.get("mixch", "0"))
        try:
            number = int(value)
        except ValueError:
            number = 0
        result.append({"track": track.get("name", ""), "channel": number})
    return result
