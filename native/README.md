# Native LMMS Bridge (Skeleton)

This directory contains a planned native companion for LMMS. It is **not built** in the current environment because no C++/Qt toolchain is installed.

## Build Requirements

- CMake
- C++17 compiler
- Qt 5.4+ development files
- LMMS source code (matching installed version 1.2.2)

## Intended Architecture

- A companion component integrated with LMMS (plugin or patched build).
- IPC over Windows named pipe `\\\\.\\pipe\\lmms-mcp-bridge`.
- Versioned JSON protocol (see `src/lmms_mcp/bridge/protocol.py`).

## Status

- Protocol and Python client implemented.
- Native component not implemented/built due to missing toolchain.
- Bridge MCP tools report unavailable.