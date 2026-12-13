"""Small helpers for Messages-API-shaped data.

The harness in this module keeps every message as a plain dict in the same shape
the Claude Messages API uses, so the mock model and the real model are
interchangeable:

    {"role": "user", "content": "Fix the backup"}
    {"role": "assistant", "content": [{"type": "text", "text": "..."},
                                       {"type": "tool_use", "id": "toolu_1",
                                        "name": "read_file", "input": {"path": "x"}}]}
    {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "toolu_1",
                                  "content": "...", "is_error": False}]}
"""

from __future__ import annotations

import json


def blocks(content):
    """Return content as a list of blocks, whether it is a string or a list."""
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return list(content or [])


def text_of(content) -> str:
    """Join the text blocks of a message's content."""
    return "\n".join(b.get("text", "") for b in blocks(content) if b.get("type") == "text").strip()


def tool_uses(content) -> list[dict]:
    return [b for b in blocks(content) if b.get("type") == "tool_use"]


def tool_results(content) -> list[dict]:
    return [b for b in blocks(content) if b.get("type") == "tool_result"]


def result_text(result_block) -> str:
    """The text inside a tool_result block (content may be a string or blocks)."""
    c = result_block.get("content", "")
    return c if isinstance(c, str) else text_of(c)


def first_user_text(messages) -> str:
    for m in messages:
        if m["role"] == "user":
            return text_of(m["content"])
    return ""


def rough_tokens(obj) -> int:
    """About 4 characters per token. Good enough for a teaching harness."""
    s = obj if isinstance(obj, str) else json.dumps(obj, default=str)
    return max(1, len(s) // 4)


def public(block: dict) -> dict:
    """Drop private keys (those starting with "_") before printing or tracing."""
    return {k: v for k, v in block.items() if not k.startswith("_")}
