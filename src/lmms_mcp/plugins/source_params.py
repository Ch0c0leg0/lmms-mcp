"""Extract LMMS plugin parameter names from C++ source.

LMMS writes parameters in ``saveSettings( _doc, _this, "name" );``.  Some
plugins (notably TripleOscillator) build indexed names like ``"vol" + is``.
Keeping this in one place lets the instrument and effect registries expose the
same, complete set of parameter names through MCP discovery tools.
"""

from __future__ import annotations

import re

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*$")

_DIRECT = re.compile(r'saveSettings\s*\([^;]*?"([^"]+)"\s*\)')
_INDEXED = re.compile(
    r'saveSettings\s*\([^;]*?"([^"]+)"\s*\+\s*(?:is|QString::number\s*\([^)]*\))'
)
_ATTRIBUTE = re.compile(r'setAttribute\s*\(\s*"([^"]+)"')


def extract_save_settings(text: str, indexed_count: int = 3) -> list[str]:
    """Return sorted parameter names found in a plugin's C++ sources."""
    params: set[str] = set()
    for name in _INDEXED.findall(text):
        if _IDENTIFIER.fullmatch(name):
            for index in range(indexed_count):
                params.add(f"{name}{index}")
    for name in _DIRECT.findall(text):
        if _IDENTIFIER.fullmatch(name):
            params.add(name)
    for name in _ATTRIBUTE.findall(text):
        if _IDENTIFIER.fullmatch(name):
            params.add(name)
    return sorted(params)
