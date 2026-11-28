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
    server_version: str = "0.1.0"
    last_project_backup: str | None = None
    last_project_path: str | None = None
    config_path: str | None = None

    def load_feature_registry(self, path: str | Path | None = None) -> None:
        if path is None:
            path = Path(__file__).resolve().parents[3] / "config" / "feature_registry.json"
            if not path.exists():
                path = Path("config") / "feature_registry.json"
        path = Path(path)
        if not path.exists():
            raise ConfigurationError(f"Feature registry not found: {path}")
        self.feature_registry = json.loads(path.read_text(encoding="utf-8"))