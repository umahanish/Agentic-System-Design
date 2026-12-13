"""Lab 6: subagents."""

from helpers import check, workspace
from mock_model import TASKS, MockModel


def _build(ws, model=None, **kw):
    from build import build_harness

    return build_harness(model or MockModel(), ws, **kw)


def test_agent_tool_definition():
    """The Agent tool lists the subagents and asks for a full prompt"""
    from build import default_agents
    from subagents import SubagentRunner

    d = SubagentRunner(default_agents()).tool().definition()
    props = d["input_schema"]["properties"]
    check(set(d["input_schema"]["required"]) == {"subagent_type", "description", "prompt"}, "keep the schema")
    check(props["subagent_type"]["enum"] == ["helper", "researcher"], "the enum lists the subagent names")


def test_fresh_context_and_fewer_tools():
    """The child sees only its own prompt and only its own tools"""
    with workspace() as ws:
        model = MockModel()
        r = _build(ws, model, hooks=False).run(TASKS["delegate"])
        child_calls = [c for c in model.log if c["system"].startswith("You are a read-only researcher")]
        check(child_calls, "the child must run with the definition's prompt as its system prompt")
        first = child_calls[0]
        check(len(first["messages"]) == 1 and first["messages"][0]["content"].startswith("Read logs/backup.log"),
              "fresh context: the child's first call has only the prompt the parent wrote")
        check(first["tools"] == ["list_files", "read_file"],
              f"the researcher may use only read_file and list_files, got {first['tools']}")
        check(r.subtype == "success", f"expected success, got {r.subtype}")


def test_only_final_text_returns():
    """The parent gets the child's answer, not its tool calls"""
    with workspace() as ws:
        h = _build(ws, hooks=False)
        r = h.run(TASKS["delegate"])
        parent_tools = [b["name"] for m in r.messages if m["role"] == "assistant"
                        for b in m["content"] if b.get("type") == "tool_use"]
        check(parent_tools.count("read_file") == 0, "the child's read_file calls must not appear in the parent history")
        results = [b for m in r.messages if m["role"] == "user" and isinstance(m["content"], list)
                   for b in m["content"] if b.get("type") == "tool_result"]
        check(results[0]["content"].startswith("ROOT CAUSE"), "the Agent tool result is the child's final text")


def test_depth_limit():
    """Agents cannot spawn agents forever"""
    with workspace() as ws:
        model = MockModel()
        r = _build(ws, model, hooks=False, max_depth=2).run(TASKS["recurse"])
        depth_calls = [c for c in model.log if c["system"] == "You are a helper agent."]
        check(r.subtype == "success", f"the run should end cleanly, got {r.subtype}")
        check(len(depth_calls) <= 4, "the helper kept spawning helpers: check parent.depth + 1 > max_depth")
        check(any("max subagent depth" in str(c["messages"]) for c in model.log),
              "raise an error with 'max subagent depth' so the model sees why")


def test_shared_budget():
    """The child's tokens count against the parent's budget"""
    class Counting(MockModel):
        total = 0

        def create(self, system, tools, messages, **kw):
            r = super().create(system, tools, messages)
            Counting.total += r["usage"]["input_tokens"]
            return r

    with workspace() as ws:
        h = _build(ws, Counting(), hooks=False)
        h.run(TASKS["delegate"])
        check(h.budget.input_tokens == Counting.total,
              "every model call, the child's included, must land in one shared budget (parent.spawn passes it)")


def test_child_still_gated():
    """A subagent is not a way around the permission gate"""
    with workspace() as ws:
        model = MockModel()
        r = _build(ws, model, hooks=False, deny=["read_file(logs/*)"]).run(TASKS["delegate"])
        child = [c for c in model.log if c["system"].startswith("You are a read-only researcher")]
        check(any("Permission denied" in str(c["messages"]) for c in child),
              "the child's read of logs/ must be denied by the parent's deny rule: spawn with the same policy")
        check(r.subtype == "success", "the run should still finish")
