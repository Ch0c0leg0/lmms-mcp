"""Versioned IPC protocol for the LMMS native bridge."""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, asdict
from typing import Any

PROTOCOL_VERSION = "1.0"


@dataclass
class BridgeRequest:
    protocol_version: str = PROTOCOL_VERSION
    request_id: str = ""
    operation: str = ""
    target: str | None = None
    params: dict[str, Any] | None = None
    timeout_ms: int = 5000

    def __post_init__(self):
        if not self.request_id:
            self.request_id = str(uuid.uuid4())
        if self.params is None:
            self.params = {}

    def to_json(self) -> str:
        return json.dumps(asdict(self), separators=(",", ":"))

    @classmethod
    def from_json(cls, raw: str) -> "BridgeRequest":
        data = json.loads(raw)
        if data.get("protocol_version") != PROTOCOL_VERSION:
            raise ValueError(f"Unsupported protocol version: {data.get('protocol_version')}")
        if not data.get("operation"):
            raise ValueError("Missing operation in request")
        return cls(**data)


@dataclass
class BridgeResponse:
    protocol_version: str = PROTOCOL_VERSION
    request_id: str = ""
    success: bool = False
    result: Any = None
    error: dict[str, Any] | None = None
    metadata: dict[str, Any] | None = None

    def to_json(self) -> str:
        return json.dumps(asdict(self), separators=(",", ":"))

    @classmethod
    def from_json(cls, raw: str) -> "BridgeResponse":
        data = json.loads(raw)
        if data.get("protocol_version") != PROTOCOL_VERSION:
            raise ValueError(f"Unsupported protocol version: {data.get('protocol_version')}")
        return cls(**data)