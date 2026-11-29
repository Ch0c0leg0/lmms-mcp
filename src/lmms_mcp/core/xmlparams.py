"""Shared helpers for reading and writing nested LMMS XML parameters."""

from __future__ import annotations

from typing import Any

from lxml import etree


def element_map(element: etree._Element) -> dict[str, Any]:
    """Serialize an element's attributes and nested children recursively."""
    result: dict[str, Any] = dict(element.attrib)
    for child in element:
        if len(child) == 0 and not child.attrib:
            continue
        key = child.tag
        if key in result:
            key = f"{key}[]"
        result[key] = element_map(child)
    return result


def descend(element: etree._Element, parts: list[str]) -> etree._Element:
    """Find or create a chain of child elements by tag name."""
    current = element
    for part in parts:
        child = current.find(part)
        if child is None:
            child = etree.SubElement(current, part)
        current = child
    return current


def apply_params(element: etree._Element, params: dict, aliases: dict[str, str] | None = None) -> list[str]:
    """Apply attributes and dotted paths to an XML element.

    ``foo.bar`` targets the ``bar`` attribute of the ``<foo>`` child, creating
    the child if needed.  Plain keys target attributes on ``element`` itself.
    Returns the list of keys actually applied (after alias resolution).
    """
    applied: list[str] = []
    for key, value in params.items():
        resolved = aliases.get(key, key) if aliases else key
        if "." in resolved:
            parts = [part for part in resolved.split(".") if part]
            if not parts:
                continue
            descend(element, parts[:-1]).set(parts[-1], str(value))
        else:
            element.set(resolved, str(value))
        applied.append(resolved)
    return applied
