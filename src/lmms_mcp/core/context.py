"""Runtime context shared by MCP handlers."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .errors import ConfigurationError


@dataclass
class ServerContext:
    settings: Any
    feature_registry: dict[str, Any] = field(default_factory=dict)
    server_version: str = "1.2.1"
    last_project_backup: str | None = None
    last_project_path: str | None = None
    config_path: str | None = None
    undo_stack: list[tuple[str, str]] = field(default_factory=list)

    def record_change(self, project_path: str, backup_path: str | None) -> None:
        """Remember a committed change so it can be undone later."""
        self.last_project_path = project_path
        self.last_project_backup = backup_path
        if backup_path and Path(backup_path).exists():
            self.undo_stack.append((project_path, backup_path))
            if len(self.undo_stack) > 50:
                self.undo_stack.pop(0)

    def load_feature_registry(self, path: str | Path | None = None) -> None:
        if path is None:
            path = Path(__file__).resolve().parents[3] / "config" / "feature_registry.json"
            if not path.exists():
                path = Path("config") / "feature_registry.json"
        path = Path(path)
        if not path.exists():
            raise ConfigurationError(f"Feature registry not found: {path}")
        self.feature_registry = json.loads(path.read_text(encoding="utf-8"))