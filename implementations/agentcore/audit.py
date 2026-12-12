"""Audit log: one JSON line per event, tied together by a trace id.

In production this goes to OpenTelemetry and a write-once audit store.
Here it is a JSONL file you can open in any editor.
"""

from __future__ import annotations

import json
import time
import uuid
from typing import Any


def new_trace_id() -> str:
    return uuid.uuid4().hex[:16]


class AuditLog:
    def __init__(self, path: str | None = None):
        self.path = path
        self.events: list[dict[str, Any]] = []

    def event(self, trace_id: str, kind: str, **data: Any) -> None:
        record = {"ts": round(time.time(), 3), "trace_id": trace_id, "kind": kind, **data}
        self.events.append(record)
        if self.path:
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(json.dumps(record, default=str) + "\n")

    def for_trace(self, trace_id: str) -> list[dict[str, Any]]:
        return [e for e in self.events if e["trace_id"] == trace_id]
