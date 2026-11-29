"""Configuration loading and validation for the LMMS MCP server."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator

from .core.errors import LMMSMCPPermissionError


class SafetySettings(BaseModel):
    allow_gui_automation: bool = False
    allow_project_writes: bool = True
    allow_rendering: bool = True
    require_project_backups: bool = True


class GuiAutomationSettings(BaseModel):
    enabled: bool = False
    coordinate_backend: str = "win32"
    screenshot_directory: str | None = None


class BridgeSettings(BaseModel):
    enabled: bool = False
    endpoint: str | None = None


class ServerSettings(BaseModel):
    lmms_executable: str
    lmms_source_root: str | None = None
    working_directory: str
    authorized_project_directories: list[str] = Field(default_factory=list)
    backup_directory: str
    default_export_directory: str
    logging_level: str = "INFO"
    safety: SafetySettings = Field(default_factory=SafetySettings)
    gui_automation: GuiAutomationSettings = Field(default_factory=GuiAutomationSettings)
    native_bridge: BridgeSettings = Field(default_factory=BridgeSettings)

    @field_validator("logging_level")
    @classmethod
    def validate_logging_level(cls, value: str) -> str:
        allowed = {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}
        upper = value.upper()
        if upper not in allowed:
            raise ValueError(f"logging_level must be one of {sorted(allowed)}")
        return upper

    @field_validator("lmms_executable")
    @classmethod
    def validate_lmms_executable(cls, value: str) -> str:
        path = Path(value)
        if not path.exists():
            raise ValueError(f"LMMS executable does not exist: {value}")
        return str(path)

    def resolve_paths(self) -> None:
        if self.lmms_source_root:
            self.lmms_source_root = str(Path(self.lmms_source_root).expanduser().resolve(strict=False))
        for field in (
            "working_directory",
            "backup_directory",
            "default_export_directory",
        ):
            setattr(self, field, str(Path(getattr(self, field)).expanduser().resolve(strict=False)))
        self.authorized_project_directories = [
            str(Path(p).expanduser().resolve(strict=False)) for p in self.authorized_project_directories
        ]
        if self.gui_automation.screenshot_directory:
            self.gui_automation.screenshot_directory = str(
                Path(self.gui_automation.screenshot_directory).expanduser().resolve(strict=False)
            )

    def is_path_authorized(self, path: str | Path) -> bool:
        target = Path(path).expanduser().resolve(strict=False)
        for directory in self.authorized_project_directories:
            try:
                target.relative_to(Path(directory))
                return True
            except ValueError:
                continue
        return False

    def require_path(self, path: str | Path, purpose: str = "path") -> Path:
        """Resolve a path and reject anything outside authorized directories."""
        target = Path(path).expanduser().resolve(strict=False)
        if not self.is_path_authorized(target):
            raise LMMSMCPPermissionError(f"Path not authorized for {purpose}: {path}")
        return target

    def require_write(self) -> None:
        if not self.safety.allow_project_writes:
            raise LMMSMCPPermissionError("Project writes are disabled by configuration")

    def require_render(self) -> None:
        if not self.safety.allow_rendering:
            raise LMMSMCPPermissionError("Rendering is disabled by configuration")

    def require_gui(self) -> None:
        if not (self.safety.allow_gui_automation and self.gui_automation.enabled):
            raise LMMSMCPPermissionError("GUI automation is disabled by configuration")

    def require_backup(self) -> None:
        if self.safety.require_project_backups and not self.backup_directory:
            raise LMMSMCPPermissionError("A backup directory is required by configuration")


def _default_config() -> dict[str, Any]:
    home = Path.home()
    # Prefer the moved LMMS installation, fall back to the original location.
    for candidate in (
        home / "Documents" / "LMMS-Tout" / "LMMSPortable" / "App" / "LMMS" / "lmms.exe",
        home / "Documents" / "LMMSPortable" / "App" / "LMMS" / "lmms.exe",
    ):
        if candidate.exists():
            lmms_root = candidate
            break
    else:
        lmms_root = home / "Documents" / "LMMS-Tout" / "LMMSPortable" / "App" / "LMMS" / "lmms.exe"
    working = home / "Documents" / "LMMS-Tout" / "lmms"
    if not working.exists():
        working = home / "Documents" / "lmms"
    return {
        "lmms_executable": str(lmms_root),
        "lmms_source_root": None,
        "working_directory": str(working),
        "authorized_project_directories": [str(working)],
        "backup_directory": str(home / "Documents" / "lmms-mcp-backups"),
        "default_export_directory": str(home / "Documents" / "lmms-mcp-exports"),
        "logging_level": "INFO",
        "safety": {
            "allow_gui_automation": False,
            "allow_project_writes": True,
            "allow_rendering": True,
            "require_project_backups": True,
        },
        "gui_automation": {
            "enabled": False,
            "coordinate_backend": "win32",
            "screenshot_directory": str(home / "Documents" / "lmms-mcp-screenshots"),
        },
        "native_bridge": {
            "enabled": False,
            "endpoint": None,
        },
    }


def load_settings(config_path: str | Path | None = None) -> ServerSettings:
    if config_path is None:
        config_path = os.environ.get("LMMS_MCP_CONFIG")
    if config_path is None:
        # Default to package-adjacent config/default.json if present.
        candidate = Path(__file__).resolve().parents[2] / "config" / "default.json"
        if candidate.exists():
            config_path = candidate
    if config_path is not None and Path(config_path).exists():
        data = json.loads(Path(config_path).read_text(encoding="utf-8"))
    else:
        data = _default_config()
    settings = ServerSettings.model_validate(data)
    settings.resolve_paths()
    return settings