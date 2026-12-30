#!/usr/bin/env python3
"""The same hub, called with the official MCP Python SDK instead of mcphub.client.

    python -m pip install "mcp>=2.3,<3"
    python apps/sdk_client.py

Proves the point of a shared platform: teams pick their own MCP client library and
reach the same endpoints. This file uses the SDK's 2.x API (mcp.client.client.Client);
with the 1.x SDK the names differ (ClientSession and streamablehttp_client).
It signs in with the claude-code API key, read from .hub/credentials/ or HUB_API_KEY.
"""
from __future__ import annotations

import asyncio
import os
import sys
from pathlib import Path

try:
    import httpx2
    from mcp.client.client import Client
    from mcp.client.streamable_http import streamable_http_client
except ImportError:
    sys.exit('This example needs the MCP Python SDK 2.x: python -m pip install "mcp>=2.3,<3"')

HUB = os.environ.get("HUB_URL", "http://127.0.0.1:8800")
KEY_FILE = Path(__file__).resolve().parent.parent / ".hub" / "credentials" / "claude-code.txt"


async def main() -> int:
    key = os.environ.get("HUB_API_KEY") or KEY_FILE.read_text(encoding="utf-8").strip()
    # trust_env=False: never send localhost traffic through a corporate proxy.
    async with httpx2.AsyncClient(headers={"Authorization": f"Bearer {key}"}, trust_env=False) as http:
        async with Client(streamable_http_client(f"{HUB}/mcp", http_client=http)) as client:
            tools = (await client.list_tools()).tools
            print(f"Protocol {client.protocol_version}: {len(tools)} tools")
            for tool in tools:
                print(f"  {tool.name}")
            result = await client.call_tool("sast__quality_gate", {"project": "orders-api"})
            print("orders-api SAST gate:", result.structured_content)
            denied = await client.call_tool("kb__propose_article", {"title": "x", "body": "y"})
            print("claude-code trying a kb:write tool:", denied.content[0].text)
    return 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
