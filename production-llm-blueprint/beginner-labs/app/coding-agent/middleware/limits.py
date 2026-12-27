"""Limits: refuse messages that are too long, and stop a turn that calls too many tools."""

from __future__ import annotations

import os

from middleware import Middleware


class LimitReached(RuntimeError):
    pass


class Limits(Middleware):
    def __init__(self, max_chars: int | None = None, max_tool_calls: int | None = None):
        self.max_chars = max_chars or int(os.getenv("MAX_MESSAGE_CHARS", "4000"))
        self.max_tool_calls = max_tool_calls or int(os.getenv("MAX_TOOL_CALLS", "5"))
        self.calls = 0

    def before_turn(self, session_id: str, text: str) -> str:
        self.calls = 0
        if len(text) > self.max_chars:
            raise LimitReached(f"message is {len(text)} characters; the limit is {self.max_chars}")
        return text

    def before_tool(self, name: str, arguments: dict) -> None:
        self.calls += 1
        if self.calls > self.max_tool_calls:
            raise LimitReached(f"more than {self.max_tool_calls} tool calls in one turn")
