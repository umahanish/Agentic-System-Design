"""Audit log: one JSON line per event, tied together by a trace id.

In production this goes to OpenTelemetry and a write-once audit store.
Here it is a JSONL file you can open in any editor. Use the path "-" to write
to standard output instead, which is what containers should do (the cluster's
log collector picks it up).
"""

from __future__ import annotations

import json
import sys
import threading
import time
import uuid
from typing import Any


def new_trace_id() -> str:
    return uuid.uuid4().hex[:16]


class AuditLog:
    def __init__(self, path: str | None = None):
        self.path = path
        self.events: list[dict[str, Any]] = []
        self._lock = threading.Lock()  # the HTTP server handles requests on several threads
        self.max_events = 10_000       # keep memory bounded in long-running servers

    def event(self, trace_id: str, kind: str, **data: Any) -> None:
        record = {"ts": round(time.time(), 3), "trace_id": trace_id, "kind": kind, **data}
        line = json.dumps(record, default=str)
        with self._lock:
            self.events.append(record)
            if len(self.events) > self.max_events:
                del self.events[: len(self.events) - self.max_events]
            if self.path == "-":
                sys.stdout.write(line + "\n")
                sys.stdout.flush()
            elif self.path:
                with open(self.path, "a", encoding="utf-8") as f:
                    f.write(line + "\n")

    def for_trace(self, trace_id: str) -> list[dict[str, Any]]:
        return [e for e in self.events if e["trace_id"] == trace_id]
