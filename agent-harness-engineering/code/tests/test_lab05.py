"""Lab 5: context management and compaction."""

from context import ContextManager, render_transcript
from helpers import check, workspace
from mock_model import MockModel, ScriptedModel, say


def _history():
    return [
        {"role": "user", "content": "Audit all 12 servers: read each servers/srvNN.log and report which ones have failed."},
        {"role": "assistant", "content": [{"type": "tool_use", "id": "t1", "name": "read_file",
                                           "input": {"path": "servers/srv03.log"}}]},
        {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1",
                                      "content": "host: srv03\nstatus: FAILED\nERROR disk full"}]},
    ]


def test_should_compact():
    """Compact when the estimate reaches threshold x window"""
    cm = ContextManager(MockModel(), context_window=1000, threshold=0.5)
    small = [{"role": "user", "content": "hi"}]
    big = [{"role": "user", "content": "x" * 4000}]
    check(not cm.should_compact("sys", [], small), "a tiny history should not trigger compaction")
    check(cm.should_compact("sys", [], big), "about 1000 tokens against a 500-token threshold must trigger it")


def test_safe_to_compact():
    """Never compact while a tool_use is waiting for its result"""
    h = _history()
    check(ContextManager.safe_to_compact(h), "every tool_use has its result: safe")
    check(not ContextManager.safe_to_compact(h[:2]), "a tool_use without a tool_result: not safe")


def test_transcript_keeps_tool_results():
    """The summarizer must see tool calls and tool results"""
    t = render_transcript(_history())
    check("servers/srv03.log" in t and "status: FAILED" in t, "include tool calls and tool result text")


def test_compact_shape():
    """Compaction returns one user message: the task, the summary, and how to continue"""
    archived = []

    class Hooks:
        def run_event(self, event, payload):
            archived.append((event, payload["trigger"], len(payload["messages"])))

    model = ScriptedModel([say("FILES_DONE=srv03\nFAILED=srv03")])
    cm = ContextManager(model, hooks=Hooks())
    new = cm.compact(_history(), trigger="manual")
    check(archived == [("PreCompact", "manual", 3)], "run the PreCompact hook with the trigger and the full history")
    check(len(new) == 1 and new[0]["role"] == "user", "return exactly one user message")
    text = new[0]["content"]
    check(text.startswith("Audit all 12 servers"), "start with the original task so the goal survives")
    check("FILES_DONE=srv03" in text, "include the summary the model wrote")
    check(model.log[0]["tools"] == [], "the summary call needs no tools")
    check(cm.compactions == 1, "count compactions")


def test_end_to_end_audit():
    """The 12-server audit fits a small window and still finds every failure"""
    from build import build_harness
    from mock_model import TASKS

    with workspace() as ws:
        model = MockModel()
        h = build_harness(model, ws, context_window=4000, max_turns=20, subagents=False)
        r = h.run(TASKS["audit"])
        check(h.context.compactions >= 1, "the audit should overflow a 4000-token window and compact")
        check(r.subtype == "success", f"expected success, got {r.subtype}")
        for s in ("srv03", "srv07", "srv11"):
            check(s in r.text, f"{s} failed but the final answer does not say so: the summary lost a finding")
        check("srv05" not in r.text, "srv05 is fine but is reported as failed")
        systems = {c["system"] for c in model.log if "SUMMARIZE" not in c["system"]}
        check(len(systems) == 1 and "Project memory" in systems.pop(),
              "the system prompt (with AGENT.md) must stay the same across compaction")
        check(list((ws / ".harness" / "transcripts").glob("compact-*.jsonl")), "the PreCompact hook archives history")
