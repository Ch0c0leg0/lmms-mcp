"""Entry point for the LMMS MCP server."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure src layout works when invoked directly.
ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from lmms_mcp.core.logging import setup_logging
from lmms_mcp.server import create_server


def main() -> None:
    parser = argparse.ArgumentParser(description="LMMS OpenCode MCP server")
    parser.add_argument("--config", help="Path to configuration JSON file")
    args = parser.parse_args()

    setup_logging("INFO", "lmms_mcp")
    mcp = create_server(args.config)
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()