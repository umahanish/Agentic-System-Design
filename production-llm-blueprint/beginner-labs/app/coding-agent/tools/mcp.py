"""tools/mcp.py: connect to a remote MCP server and offer its tools to the model.

MCP_URL is the server's address, for example http://localhost:8000/mcp (lab 2) or
http://mcp-tools:8000/mcp inside Docker Compose and Kubernetes (labs 4 and 7). Empty = no MCP tools.

It uses the official MCP Python SDK (`pip install mcp`). Without the package, or when the server
is down, the agent still runs with its built-in tools, and /health/deps says what is wrong.
"""

from __future__ import annotations

import asyncio
import json
import os
import time


def _to_openai(tool) -> dict:
    schema = getattr(tool, "inputSchema", None) or getattr(tool, "input_schema", None) or {"type": "object"}
    return {"type": "function", "function": {"name": tool.name, "description": tool.description or "",
                                             "parameters": schema}}


class MCPTools:
    def __init__(self, url: str | None = None, refresh_seconds: float = 60):
        self.url = url if url is not None else os.getenv("MCP_URL", "")
        self.refresh_seconds = refresh_seconds
        self._specs: list[dict] = []
        self._loaded_at = 0.0
        self.error = ""

    async def _list(self) -> list[dict]:
        from mcp import Client

        async with Client(self.url) as client:
            return [_to_openai(t) for t in (await client.list_tools()).tools]

    async def _call(self, name: str, arguments: dict) -> str:
        from mcp import Client

        async with Client(self.url) as client:
            result = await client.call_tool(name, arguments)
        parts = [getattr(c, "text", "") or json.dumps(getattr(c, "model_dump", dict)()) for c in result.content]
        text = "\n".join(p for p in parts if p)
        return ("ERROR: " + text) if getattr(result, "is_error", False) else text

    def specs(self) -> list[dict]:
        """The server's tools in the model's format. Cached for a minute; [] when there is no server."""
        if not self.url:
            return []
        if time.monotonic() - self._loaded_at > self.refresh_seconds or not self._specs:
            try:
                self._specs, self.error = asyncio.run(self._list()), ""
            except Exception as err:  # noqa: BLE001 - any failure: no MCP tools this turn
                self._specs, self.error = [], f"{type(err).__name__}: {err}"
            self._loaded_at = time.monotonic()
        return self._specs

    def has(self, name: str) -> bool:
        return any(s["function"]["name"] == name for s in self.specs())

    def call(self, name: str, arguments: dict) -> str:
        try:
            return asyncio.run(self._call(name, arguments))
        except Exception as err:  # noqa: BLE001 - give the model the error as text
            return f"ERROR calling {name}: {type(err).__name__}: {err}"

    def ping(self) -> tuple[bool, str]:
        if not self.url:
            return True, "no MCP_URL set: built-in tools only"
        self._loaded_at = 0.0
        names = [s["function"]["name"] for s in self.specs()]
        if self.error:
            return False, f"cannot list tools at {self.url}: {self.error}"
        return True, f"{len(names)} tools at {self.url}: {', '.join(names)}"
