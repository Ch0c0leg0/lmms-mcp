# Native LMMS Bridge

## Status

The native bridge is **not implemented/built** in this environment. No C++/Qt toolchain is installed, and the user is not an administrator.

## Implemented Components

- Versioned JSON protocol (`bridge/protocol.py`).
- Python client for Windows named pipes (`bridge/client.py`).
- MCP tools: `lmms_bridge_status`, `lmms_bridge_connect`, `lmms_bridge_disconnect`, `lmms_bridge_call`.
- Native skeleton documentation (`native/README.md`).

## Required to Complete

- CMake, C++ compiler, Qt development files.
- LMMS source matching version 1.2.2.
- Native companion integrated with LMMS.

## Fallback

When the bridge is unavailable, use project-file editing, CLI rendering, plugin parameter editing, and best-effort GUI automation.