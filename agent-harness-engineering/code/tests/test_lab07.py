"""Lab 7: tracing."""

import json
import os
import tempfile

from helpers import check, workspace
from tracing import Tracer, load, render_tree, summarize


def test_spans_nest_and_write_jsonl():
    """Spans record parent ids and are written as JSON lines"""
    path = os.path.join(tempfile.mkdtemp(), "t.jsonl")
    tr = Tracer(path)
    with tr.span("outer", "session") as a:
        with tr.span("inner", "tool_call", tool="read_file") as b:
            b.set(decision="allow:read_only")
    check(b.parent_id == a.id and a.parent_id is None, "the parent is the span on top of the stack")
    check(b.end is not None and b.end >= b.start, "set end when the span closes")
    rows = [json.loads(line) for line in open(path)]
    check(len(rows) == 2 and {r["name"] for r in rows} == {"outer", "inner"}, "write one JSON line per span")
    check(rows[0]["attrs"]["decision"] == "allow:read_only", "attributes set during the span are saved")


def test_errors_recorded():
    """A failing span is marked error and the exception still propagates"""
    tr = Tracer()
    try:
        with tr.span("boom", "tool_call"):
            raise ValueError("bad")
    except ValueError:
        pass
    else:
        raise AssertionError("FIX: re-raise the exception after recording it")
    check(tr.spans[0].status == "error" and "bad" in tr.spans[0].attrs.get("error", ""), "record status and error")


def test_harness_trace():
    """A real run produces session, model and tool spans with tokens, cost and decisions"""
    from build import build_harness
    from mock_model import TASKS, MockModel

    with workspace() as ws:
        tr = Tracer()
        r = build_harness(MockModel(), ws, tracer=tr, subagents=False, hooks=False).run(TASKS["cleanup"])
        kinds = [s.kind for s in tr.spans]
        check(kinds.count("session") == 1 and kinds.count("model_call") == r.turns, "one model_call span per turn")
        model_spans = [s for s in tr.spans if s.kind == "model_call"]
        check(all(s.attrs["input_tokens"] > 0 and s.attrs["cost_usd"] > 0 for s in model_spans), "tokens and cost")
        check(any(s.attrs.get("decision", "").startswith("deny") for s in tr.spans if s.kind == "tool_call"),
              "the denied rm must show up as a deny decision")


def test_summarize_and_tree():
    """Totals add up and the tree prints children under parents"""
    from build import build_harness
    from mock_model import TASKS, MockModel

    with workspace() as ws:
        path = str(ws / "trace.jsonl")
        h = build_harness(MockModel(), ws, trace_path=path, hooks=False)
        h.run(TASKS["delegate"])
        total = summarize(load(path))
        check(total["model_calls"] == 6 and total["tool_calls"] == 5, f"count model and tool spans, got {total}")
        check(abs(total["cost_usd"] - h.budget.spent_usd) < 1e-6, "the trace's cost must match the budget's")
        tree = render_tree(load(path))
        check("\n    session (researcher)" in tree, "the subagent's session nests under the Agent tool span")
