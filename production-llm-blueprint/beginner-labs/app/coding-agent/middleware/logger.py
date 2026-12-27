"""TurnLogger: print one JSON line per turn, so `docker compose logs agent` and `kubectl logs` show it."""

from __future__ import annotations

import json
import sys
import time

from middleware import Middleware


class TurnLogger(Middleware):
    def __init__(self):
        self.started = 0.0
        self.tools: list[str] = []

    def before_turn(self, session_id: str, text: str) -> str:
        self.started, self.tools = time.monotonic(), []
        return text

    def before_tool(self, name: str, arguments: dict) -> None:
        self.tools.append(name)

    def after_turn(self, session_id: str, answer: str) -> str:
        line = {"event": "turn", "session": session_id, "tools": self.tools,
                "seconds": round(time.monotonic() - self.started, 2), "answer_chars": len(answer)}
        print(json.dumps(line), file=sys.stderr, flush=True)
        return answer
