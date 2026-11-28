"""Standardized error types for the LMMS MCP server."""

from __future__ import annotations


class LMMSError(Exception):
    """Base error with a stable code."""

    code: str = "LMMS_ERROR"

    def __init__(self, message: str, *, code: str | None = None, details: dict | None = None):
        super().__init__(message)
        if code is not None:
            self.code = code
        self.details = details or {}

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "message": str(self),
            "details": self.details,
        }


class ConfigurationError(LMMSError):
    code = "CONFIGURATION_ERROR"


class LMMSMCPEnvironmentError(LMMSError):
    code = "ENVIRONMENT_ERROR"


# Backward-compatible alias
EnvironmentError = LMMSMCPEnvironmentError  # noqa: A001


class MCPError(LMMSError):
    code = "MCP_ERROR"


class LMMSRuntimeError(LMMSError):
    code = "LMMS_RUNTIME_ERROR"


class ProjectError(LMMSError):
    code = "PROJECT_ERROR"


class GUIError(LMMSError):
    code = "GUI_ERROR"


class BridgeError(LMMSError):
    code = "BRIDGE_ERROR"


class LMMSMCPPermissionError(LMMSError):
    code = "PERMISSION_ERROR"


# Backward-compatible alias
PermissionError = LMMSMCPPermissionError  # noqa: A001


class ValidationError(LMMSError):
    code = "VALIDATION_ERROR"