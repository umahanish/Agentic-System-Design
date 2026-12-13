"""Lab 7: tracing. Record every model call and tool call as a span you can read later.

An agent that ran for ten minutes and spent two dollars is a black box unless
the harness wrote down what happened. A trace is a tree of spans:

    session (main)
      model turn 1           tokens in/out, cost, stop_reason
      tool read_file         decision, error or not, output size
      tool Agent
        session (researcher) the subagent's own spans nest here
      model turn 2
      ...

Each span is one JSON line in a .jsonl file, the same shape OpenTelemetry uses
(id, parent id, name, start, end, attributes, status), so you can later send it
to a real tracing backend. Never put secrets or full file contents in a span:
record sizes, names and decisions.
"""

from __future__ import annotations

import json
import os
import tempfile
import time
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field


def checked_trace_path(path) -> str:
    """Return the full path of a trace file, but only under this folder or the temp folder.

    The trace path comes from the command line, so the harness refuses one that
    climbs out (like ../../etc/x) instead of writing wherever it points.
    """
    full = os.path.realpath(path)
    for base in (os.getcwd(), tempfile.gettempdir()):
        root = os.path.realpath(base)
        if full.startswith(root + os.sep):
            return full
    raise ValueError(f"trace file must be inside {os.getcwd()} or the temp folder: {path}")


@dataclass
class Span:
    id: str
    parent_id: str | None
    name: str
    kind: str                      # session | model_call | tool_call | compaction | internal
    start: float
    end: float | None = None
    status: str = "ok"             # ok | error
    attrs: dict = field(default_factory=dict)

    def set(self, **attrs):
        self.attrs.update(attrs)

    @property
    def duration_ms(self) -> float:
        return round(((self.end or self.start) - self.start) * 1000, 1)


class Tracer:
    def __init__(self, path=None):
        self.path = checked_trace_path(path) if path else None
        self.spans: list[Span] = []
        self._stack: list[Span] = []
        self._n = 0
        if self.path:
            open(self.path, "w").close()

    @contextmanager
    def span(self, name: str, kind: str = "internal", **attrs):
        # >>> LAB 7: Create a Span whose parent is the span on top of self._stack, push it, yield it.
        # | If the body raises: set status "error" and attrs["error"], then re-raise.
        # | Finally: pop it, set end = time.time(), append to self.spans, and if self.path is set
        # | write json.dumps(asdict(span)) + "\n" to the file.
        self._n += 1
        parent = self._stack[-1].id if self._stack else None
        s = Span(f"s{self._n}", parent, name, kind, time.time(), attrs=dict(attrs))
        self._stack.append(s)
        try:
            yield s
        except Exception as e:
            s.status = "error"
            s.attrs["error"] = f"{type(e).__name__}: {e}"
            raise
        finally:
            self._stack.pop()
            s.end = time.time()
            self.spans.append(s)
            if self.path:
                with open(self.path, "a") as f:
                    f.write(json.dumps(asdict(s), default=str) + "\n")
        # <<< LAB 7


def summarize(spans) -> dict:
    """Totals for a run: what it cost and what it did."""
    # >>> LAB 7: Add up model_call spans (count, input_tokens, output_tokens, cost_usd) and tool_call spans
    # | (count, denied = decision starting with "deny", errors = is_error True). Round cost to 6 places.
    total = {"model_calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0,
             "tool_calls": 0, "denied": 0, "tool_errors": 0, "compactions": 0}
    for s in spans:
        a = s.attrs if isinstance(s, Span) else s["attrs"]
        kind = s.kind if isinstance(s, Span) else s["kind"]
        if kind == "model_call":
            total["model_calls"] += 1
            total["input_tokens"] += a.get("input_tokens", 0)
            total["output_tokens"] += a.get("output_tokens", 0)
            total["cost_usd"] += a.get("cost_usd", 0.0)
        elif kind == "tool_call":
            total["tool_calls"] += 1
            total["denied"] += str(a.get("decision", "")).startswith("deny")
            total["tool_errors"] += bool(a.get("is_error"))
        elif kind == "compaction":
            total["compactions"] += 1
    total["cost_usd"] = round(total["cost_usd"], 6)
    return total
    # <<< LAB 7


def load(path) -> list[dict]:
    with open(checked_trace_path(path)) as f:
        return [json.loads(line) for line in f if line.strip()]


def render_tree(spans) -> str:
    """Print spans as an indented tree, children under their parents, in start order."""
    rows = [asdict(s) if isinstance(s, Span) else s for s in spans]
    children: dict = {}
    for r in rows:
        children.setdefault(r["parent_id"], []).append(r)
    for v in children.values():
        v.sort(key=lambda r: r["start"])
    out = []

    def walk(parent, depth):
        for r in children.get(parent, []):
            a = r["attrs"]
            bits = []
            if r["kind"] == "model_call":
                bits.append(f"{a.get('input_tokens', 0)} in / {a.get('output_tokens', 0)} out tokens, "
                            f"${a.get('cost_usd', 0):.4f}, stop={a.get('stop_reason')}")
            if r["kind"] == "tool_call":
                bits.append(f"{a.get('decision', '')}{', ERROR' if a.get('is_error') else ''}")
            if r["kind"] == "session":
                bits.append(f"{a.get('subtype', '')}")
            if r["status"] == "error":
                bits.append(f"FAILED {a.get('error', '')}")
            dur = ((r["end"] or r["start"]) - r["start"]) * 1000
            out.append(f"{'  ' * depth}{r['name']}  [{'; '.join(b for b in bits if b)}]  {dur:.0f} ms")
            walk(r["id"], depth + 1)

    walk(None, 0)
    return "\n".join(out)
