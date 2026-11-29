"""Dynamic instrument discovery and registry."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from ..plugins.source_params import extract_save_settings

KNOWN_INSTRUMENTS = {
    "audiofileprocessor", "bitinvader", "freeboy", "gigplayer", "kicker", "lb302",
    "monstro", "nes", "opulenz", "organic", "patman", "sf2player", "sfxr", "sid",
    "slicert", "stk", "tripleoscillator", "vibed", "watsyn", "xpressive", "zynaddsubfx",
    "carlapatchbay", "carlarack", "lv2instrument",
}


def _source_params(source_root: Path | None, plugin_name: str) -> list[str]:
    if source_root is None:
        return []
    # find directory case-insensitively
    plugins_dir = source_root / "plugins"
    if not plugins_dir.exists():
        return []
    target = None
    for d in plugins_dir.iterdir():
        if d.is_dir() and d.name.lower() == plugin_name.lower():
            target = d
            break
    if target is None:
        return []
    params: set[str] = set()
    for cpp in target.rglob("*.cpp"):
        try:
            text = cpp.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        params.update(extract_save_settings(text))
    return sorted(params)


def discover_instruments(lmms_root: str | Path, source_root: str | Path | None = None) -> list[dict[str, Any]]:
    lmms_root = Path(lmms_root)
    plugins_dir = lmms_root / "plugins"
    src = Path(source_root) if source_root else None
    result = []
    if plugins_dir.exists():
        for dll in sorted(plugins_dir.glob("*.dll")):
            name = dll.stem.lower()
            if name in KNOWN_INSTRUMENTS:
                result.append(
                    {
                        "name": name,
                        "display_name": dll.stem,
                        "type": "instrument",
                        "path": str(dll),
                        "parameters": _source_params(src, dll.stem),
                    }
                )
    # LADSPA instruments? none
    return result