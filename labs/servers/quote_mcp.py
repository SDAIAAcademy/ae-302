# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp>=2.3"]
# ///
"""Two tariff tools of the port authority as an MCP server (Lab 4.2): get_vessel and compute_dues, read only.

    uv run servers/quote_mcp.py                 # stdio: a host launches it as a subprocess
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # port.py lives in labs/ and only uses the standard library

import port  # noqa: E402
from mcp.server.mcpserver import MCPServer  # noqa: E402

server = MCPServer("port-quotes", title="Port authority quotes", version="1.0.0", log_level="WARNING")
p = port.Port()
server.add_tool(p.get_vessel)
server.add_tool(p.compute_dues)

if __name__ == "__main__":
    server.run()
