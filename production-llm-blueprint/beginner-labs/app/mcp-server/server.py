"""mcp-server/server.py: a small MCP server that gives the agent three tools over HTTP.

Run it (from mcp-server/):   python server.py            then it listens on http://localhost:8000/mcp
Health check for people and Kubernetes:   http://localhost:8000/health

It uses the official MCP Python SDK, version 2 (`MCPServer`; version 1 called it `FastMCP`).
"""

from __future__ import annotations

import os
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from mcp.server.mcpserver import MCPServer
from starlette.responses import JSONResponse

mcp = MCPServer("coding-tools")

GLOSSARY = {
    "variable": "A name that points to a value, like count = 3.",
    "function": "A named block of code you can run again, defined with def.",
    "list": "An ordered group of values in square brackets, like [1, 2, 3].",
    "dictionary": "Pairs of keys and values in curly brackets, like {'name': 'Asha'}.",
    "loop": "Code that repeats: for goes through items, while repeats until a condition is false.",
    "exception": "An error raised while the program runs; try and except handle it.",
    "module": "A .py file you can import to reuse its code.",
}


@mcp.tool()
def get_time(timezone: str = "Asia/Qatar") -> str:
    """The current date and time in a time zone, for example Asia/Qatar or Europe/London."""
    try:
        return datetime.now(ZoneInfo(timezone)).strftime("%Y-%m-%d %H:%M %Z")
    except (ZoneInfoNotFoundError, ValueError):
        return f"unknown time zone {timezone!r}; try Asia/Qatar"


@mcp.tool()
def word_count(text: str) -> int:
    """Count the words in a piece of text."""
    return len(text.split())


@mcp.tool()
def python_term(term: str) -> str:
    """A one-line beginner definition of a Python term such as variable, function, list or loop."""
    return GLOSSARY.get(term.strip().lower(), f"I have no entry for {term!r}. Known terms: {', '.join(GLOSSARY)}")


@mcp.custom_route("/health", methods=["GET"])
async def health(_request):
    return JSONResponse({"status": "ok", "tools": 3})


if __name__ == "__main__":
    # Inside a container the server must listen on all interfaces; Docker and Kubernetes decide who reaches it.
    mcp.run("streamable-http", host=os.getenv("HOST", "0.0.0.0"), port=int(os.getenv("PORT", "8000")))  # noqa: S104
