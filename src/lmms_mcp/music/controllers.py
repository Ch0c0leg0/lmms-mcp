"""Controller rack editing (LFO, MIDI CC, Peak) and parameter connections."""

from __future__ import annotations

import re
from typing import Any

from lxml import etree

from ..core.errors import ValidationError
from ..project.engine import ProjectEngine

_CONTROLLER_TAGS = {
    "lfo": "lfocontroller",
    "midi": "Midicontroller",
    "peak": "Peakcontroller",
}

# Common automatable model names. LMMS stores most of them as plain XML
# attributes (for example <instrumenttrack vol="100" pan="0">) and only writes a
# separate element with an ``id`` when the model is automated.
_AUTOMATABLE_ATTRS = {
    "vol", "volume", "pan", "pitch", "mastervol", "masterpitch",
    "value", "base", "amount", "amt", "velocity", "tension", "range",
}

# LMMS quotes model names that cannot be used as XML element names.
_SAFE_NAME = re.compile(r"[A-Za-z0-9._-]+")

_DEFAULTS = {
    "lfo": {
        "name": "Controller",
        "type": "1",
        "wave": "0",
        "speed": "0.5",
        "speed_numerator": "4",
        "speed_denominator": "4",
        "syncmode": "0",
        "base": "0.0",
        "amount": "1.0",
        "phase": "0.0",
        "multiplier": "0",
    },
    "midi": {
        "name": "MIDI controller",
        "type": "2",
        "inputchannel": "0",
        "inputcontroller": "1",
        "outputchannel": "1",
        "outputcontroller": "0",
        "outputprogram": "1",
        "basevelocity": "127",
        "fixedinputvelocity": "-1",
        "fixedoutputvelocity": "-1",
        "fixedoutputnote": "-1",
        "readable": "0",
        "writable": "0",
    },
    "peak": {"name": "Peak controller", "type": "3", "effectId": "0"},
}


def _container(engine: ProjectEngine, *, create: bool = False):
    song = engine.document.root.find("song")
    if song is None:
        raise ValidationError("Project has no song element")
    container = song.find("controllers")
    if container is None and create:
        container = etree.SubElement(song, "controllers")
    return container


def _controller_node_and_index(engine: ProjectEngine, selector: Any):
    """Resolve a controller by rack index, numeric string index, or name."""
    container = _container(engine)
    if container is None:
        raise ValidationError("Project has no controllers")
    nodes = list(container)
    if isinstance(selector, int):
        if 0 <= selector < len(nodes):
            return nodes[selector], selector
        raise ValidationError(f"Controller index {selector} out of range (have {len(nodes)})")
    text = str(selector)
    for index, node in enumerate(nodes):
        if node.get("name") == text:
            return node, index
    if text.isdigit() and 0 <= int(text) < len(nodes):
        return nodes[int(text)], int(text)
    raise ValidationError(f"Controller not found: {selector}")


def list_controllers(engine: ProjectEngine) -> list[dict[str, Any]]:
    """List controllers and the parameter connections that point at them."""
    container = _container(engine)
    if container is None:
        return []
    links_by_index: dict[int, list[dict[str, Any]]] = {}
    for owner in engine.document.root.iter():
        connection = owner.find("connection")
        if connection is None:
            continue
        for child in connection:
            index_text = child.get("id")
            if index_text is None or not index_text.isdigit():
                continue
            parent = owner.getparent()
            links_by_index.setdefault(int(index_text), []).append(
                {
                    "parameter": child.get("nodename") or child.tag,
                    "owner": owner.tag,
                    "owner_name": owner.get("name") or (parent.get("name") if parent is not None else None),
                    "path": engine.document.tree.getpath(owner),
                }
            )

    result = []
    for index, node in enumerate(container):
        result.append(
            {
                "index": index,
                "kind": {v: k for k, v in _CONTROLLER_TAGS.items()}.get(node.tag, node.tag),
                "attributes": dict(node.attrib),
                "connections": links_by_index.get(index, []),
            }
        )
    return result


def add_controller(engine: ProjectEngine, kind: str, name: str | None = None, params: dict[str, Any] | None = None) -> dict[str, Any]:
    kind = kind.lower()
    if kind not in _CONTROLLER_TAGS:
        raise ValidationError(f"Unknown controller kind: {kind} (expected lfo, midi or peak)")
    container = _container(engine, create=True)
    attrib = dict(_DEFAULTS[kind])
    if name:
        attrib["name"] = name
    for key, value in (params or {}).items():
        attrib[key] = str(value)
    node = etree.SubElement(container, _CONTROLLER_TAGS[kind], attrib)
    return {"index": len(container) - 1, "kind": kind, **dict(node.attrib)}


def _controller_at(engine: ProjectEngine, selector: Any):
    node, _index = _controller_node_and_index(engine, selector)
    return node


def set_controller(engine: ProjectEngine, selector: Any, updates: dict[str, Any]) -> dict[str, Any]:
    node = _controller_at(engine, selector)
    for key, value in updates.items():
        if key in {"index", "kind", "connections"}:
            raise ValidationError(f"Read-only controller property: {key}")
        node.set(key, str(value))
    return dict(node.attrib)


def remove_controller(engine: ProjectEngine, selector: Any) -> bool:
    container = _container(engine)
    node = _controller_at(engine, selector)
    container.remove(node)
    return True


def list_controllable_ids(engine: ProjectEngine) -> list[dict[str, Any]]:
    """List automatable parameters addressable by ``connect_controller``.

    ``id`` is the LMMS journal id when present, otherwise ``None``. ``target``
    is the value to pass to connect/disconnect: an integer id or an XPath-like
    locator ending in ``@attribute``.
    """
    result: list[dict[str, Any]] = []
    tree = engine.document.tree
    for element in engine.document.root.iter():
        path = tree.getpath(element)
        parent = element.getparent()
        context_parent = parent.getparent() if parent is not None else None
        context = (
            context_parent.get("name")
            if context_parent is not None and context_parent.get("name")
            else (parent.get("name") if parent is not None and parent.get("name") else None)
        )
        raw_id = element.get("id")
        if raw_id is not None and raw_id.isdigit():
            result.append(
                {
                    "id": int(raw_id),
                    "target": int(raw_id),
                    "element": element.tag,
                    "path": path,
                    "parent": parent.tag if parent is not None else None,
                    "context": context,
                    "value": element.get("value"),
                }
            )
        for attribute in sorted(_AUTOMATABLE_ATTRS & set(element.attrib)):
            result.append(
                {
                    "id": None,
                    "target": f"{path}@{attribute}",
                    "element": attribute,
                    "path": path,
                    "parent": element.tag,
                    "context": context,
                    "value": element.get(attribute),
                }
            )
    return result


def _parameter_owner(engine: ProjectEngine, target: Any):
    """Return the owner element and model name for a controller target."""
    text = str(target)
    if text.isdigit():
        matches = [el for el in engine.document.root.iter() if el.get("id") == text]
        if not matches:
            raise ValidationError(f"Controllable parameter id not found: {target}")
        if len(matches) > 1:
            raise ValidationError(f"Ambiguous controllable parameter id: {target}")
        element = matches[0]
        owner = element.getparent()
        if owner is None:
            raise ValidationError(f"Parameter has no owner: {target}")
        return owner, element.get("nodename") or element.tag

    path, separator, attribute = text.rpartition("@")
    if not separator or not path.startswith("/"):
        raise ValidationError(f"Invalid parameter target: {target}")
    try:
        matches = engine.document.tree.xpath(path)
    except etree.XPathError as exc:
        raise ValidationError(f"Invalid parameter target: {target}") from exc
    if len(matches) != 1:
        raise ValidationError(f"Parameter target not found or ambiguous: {target}")
    element = matches[0]
    if attribute not in element.attrib:
        raise ValidationError(f"Parameter attribute not found: {target}")
    return element, attribute


def _connection_child(owner, model_name: str):
    connection = owner.find("connection")
    if connection is None:
        connection = etree.SubElement(owner, "connection")
    quoted = _SAFE_NAME.fullmatch(model_name) is None
    tag = "controllerconnection" if quoted else model_name
    for child in connection:
        if child.tag == tag and (not quoted or child.get("nodename") == model_name):
            return connection, child
    child = etree.SubElement(connection, tag)
    if quoted:
        child.set("nodename", model_name)
    return connection, child


def connect_controller(engine: ProjectEngine, selector: Any, target: Any) -> dict[str, Any]:
    """Connect a controller to an automatable parameter.

    LMMS stores the link on the parameter's owner, with the child tag named
    after the model and the controller's rack index as ``id``.
    """
    node, index = _controller_node_and_index(engine, selector)
    owner, model_name = _parameter_owner(engine, target)
    _connection, child = _connection_child(owner, model_name)
    already = child.get("id") == str(index)
    child.set("id", str(index))
    return {
        "controller": node.get("name"),
        "controller_id": str(index),
        "controller_index": index,
        "target_id": target,
        "target": target,
        "parameter": model_name,
        "already_connected": already,
    }


def disconnect_controller(engine: ProjectEngine, target: Any, controller: Any | None = None) -> bool:
    """Remove a controller connection from an automatable parameter."""
    index = None
    if controller is not None:
        _node, index = _controller_node_and_index(engine, controller)
    owner, model_name = _parameter_owner(engine, target)
    connection = owner.find("connection")
    if connection is None:
        return False
    quoted = _SAFE_NAME.fullmatch(model_name) is None
    tag = "controllerconnection" if quoted else model_name
    removed = False
    for child in list(connection):
        if child.tag != tag:
            continue
        if quoted and child.get("nodename") != model_name:
            continue
        if index is not None and child.get("id") != str(index):
            continue
        connection.remove(child)
        removed = True
    if len(connection) == 0:
        owner.remove(connection)
    return removed
