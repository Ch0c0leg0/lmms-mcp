"""Bundle external samples with a copy of an LMMS project."""

from __future__ import annotations

import shutil
from dataclasses import replace
from pathlib import Path
from typing import Any

from .engine import ProjectEngine
from .formats import save_document


def bundle_project(
    engine: ProjectEngine,
    output_path: str | Path,
    *,
    sample_dir_name: str = "samples",
    search_roots: list[str | Path] | None = None,
) -> dict[str, Any]:
    """Copy every external sample next to a new project copy and rewrite ``src``."""
    output = Path(output_path).expanduser().resolve(strict=False)
    if output.suffix.lower() not in {".mmp", ".mmpz"}:
        raise ValueError("Bundle output must be a .mmp or .mmpz project")
    output.parent.mkdir(parents=True, exist_ok=True)
    sample_dir = output.parent / sample_dir_name
    sample_dir.mkdir(parents=True, exist_ok=True)

    doc = replace(engine.document, path=output)
    copied: list[dict[str, str]] = []
    missing: list[str] = []
    roots = [engine.path.parent]
    roots.extend(Path(root) for root in (search_roots or []))
    search_roots = [root for root in roots if Path(root).exists()]

    for element in doc.root.iter():
        src = element.get("src")
        if not src or src.startswith("data:/") or src.lower().startswith("http"):
            continue
        if element.get("data"):  # audio already embedded in the project
            continue
        candidate = Path(src).expanduser()
        source = candidate if candidate.is_absolute() else None
        if source is None or not source.exists():
            for root in search_roots:
                probe = (root / candidate).resolve()
                if probe.exists():
                    source = probe
                    break
        if source is None or not source.is_file():
            missing.append(src)
            continue
        target = sample_dir / source.name
        counter = 0
        while target.exists() and target.resolve() != source.resolve():
            counter += 1
            target = sample_dir / f"{source.stem}_{counter}{source.suffix}"
        if not target.exists():
            shutil.copy2(source, target)
        element.set("src", (Path(sample_dir_name) / target.name).as_posix())
        copied.append({"source": str(source), "bundled": str(target)})

    save_document(doc, output, create_backup=False)
    return {
        "output": str(output),
        "sample_directory": str(sample_dir),
        "copied": copied,
        "missing": missing,
        "copied_count": len(copied),
        "missing_count": len(missing),
    }
