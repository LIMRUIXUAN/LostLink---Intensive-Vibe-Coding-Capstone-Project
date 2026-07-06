from __future__ import annotations

import argparse
from typing import Any

from .db import init_db
from .mcp_tools.registry import TOOL_REGISTRIES, execute_registered_tool


def _registered_tool(tier: str, tool_name: str):
    def registered(arguments: dict[str, Any] | None = None) -> dict:
        """Execute a LostLink tool through the permission-tiered registry."""
        return execute_registered_tool(tier, tool_name, **(arguments or {}))

    registered.__name__ = tool_name
    registered.__qualname__ = tool_name
    registered.__doc__ = f"LostLink {tier} tool: {tool_name}."
    return registered


def build_mcp_server(tier: str = "agent"):
    if tier not in TOOL_REGISTRIES:
        raise ValueError("tier must be one of: agent, staff, admin")
    from mcp.server.fastmcp import FastMCP

    mcp = FastMCP(f"LostLink {tier} tools", json_response=True)
    for tool_name in TOOL_REGISTRIES[tier]:
        mcp.tool()(_registered_tool(tier, tool_name))
    return mcp


def main() -> None:
    parser = argparse.ArgumentParser(description="Run a LostLink MCP server for one permission tier.")
    parser.add_argument("--tier", choices=tuple(TOOL_REGISTRIES), default="agent")
    parser.add_argument("--transport", choices=("stdio", "sse", "streamable-http"), default="streamable-http")
    args = parser.parse_args()
    init_db()
    build_mcp_server(args.tier).run(transport=args.transport)


if __name__ == "__main__":
    main()
