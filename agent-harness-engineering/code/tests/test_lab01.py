"""Lab 1: the agent loop."""

from helpers import check, fake_executor
from loop import agent_loop
from mock_model import ScriptedModel, say, use

TOOLS = [{"name": "read_file", "description": "x", "input_schema": {"type": "object"}}]


def _run(responses, max_turns=10, **kw):
    model = ScriptedModel(responses)
    ex = fake_executor()
    messages = [{"role": "user", "content": "hi"}]
    result = agent_loop(model, "sys", TOOLS, messages, ex, max_turns=max_turns, **kw)
    return result, model, ex, messages


def test_end_turn():
    """A plain answer ends the run with subtype success after one turn"""
    result, model, ex, _ = _run([say("Hello")])
    check(result.subtype == "success", f"stop_reason end_turn should give subtype 'success', got {result.subtype!r}")
    check(result.text == "Hello", "result.text should be the assistant's text")
    check(result.turns == 1, f"turns should count model calls: expected 1, got {result.turns}")


def test_tool_round():
    """A tool_use turn runs the tool and sends the result back"""
    result, model, ex, messages = _run([use(("read_file", {"path": "a"}), ids=["t1"]), say("done")])
    check(len(ex.log) == 1, "on stop_reason 'tool_use', call execute_tool once for each tool_use block")
    check(result.subtype == "success" and result.turns == 2, "after the tool round, call the model again")
    second = model.log[1]["messages"]
    check([m["role"] for m in second] == ["user", "assistant", "user"],
          "the second call must see: user task, assistant tool_use, user tool_result")
    check(second[2]["content"][0]["tool_use_id"] == "t1", "the tool_result must carry the tool_use id")


def test_parallel_tools_one_message():
    """Two tool_use blocks get two results in ONE user message, in order"""
    result, model, ex, messages = _run([use(("read_file", {"path": "a"}), ("read_file", {"path": "b"}),
                                            ids=["t1", "t2"]), say("done")])
    last_user = model.log[1]["messages"][-1]
    check(isinstance(last_user["content"], list) and len(last_user["content"]) == 2,
          "put ALL tool_result blocks for one assistant turn in a single user message")
    check([b["tool_use_id"] for b in last_user["content"]] == ["t1", "t2"], "keep the results in tool_use order")


def test_assistant_content_unchanged():
    """The assistant's content (thinking blocks too) is appended exactly as returned"""
    thinking = {"type": "thinking", "thinking": "", "signature": "sig-abc"}
    resp = use(("read_file", {"path": "a"}), ids=["t1"])
    resp["content"].insert(0, thinking)
    original = [dict(b) for b in resp["content"]]
    result, model, ex, messages = _run([resp, say("done")])
    check(messages[1]["content"] == original,
          "append response['content'] unchanged; do not drop, rebuild or reorder blocks (thinking blocks must "
          "be sent back exactly as received)")


def test_max_turns():
    """A model that never stops is stopped by max_turns"""
    def forever(system, tools, messages):
        return use(("read_file", {"path": "a"}), ids=[f"t{len(messages)}"])

    result, model, ex, _ = _run([forever] * 10, max_turns=3)
    check(result.subtype == "error_max_turns", f"expected subtype 'error_max_turns', got {result.subtype!r}")
    check(result.turns == 3 and len(model.log) == 3, "stop BEFORE the call that would exceed max_turns")


def test_other_stop_reasons():
    """max_tokens, refusal and pause_turn are handled on purpose"""
    r, *_ = _run([say("partial", "max_tokens")])
    check(r.subtype == "error_max_tokens", "stop_reason 'max_tokens' should give subtype 'error_max_tokens'")
    r, *_ = _run([say("", "refusal")])
    check(r.subtype == "refusal", "stop_reason 'refusal' should give subtype 'refusal'")
    r, model, *_ = _run([say("working", "pause_turn"), say("finished")])
    check(r.subtype == "success" and r.turns == 2, "on 'pause_turn', call the model again with the same history")


def test_usage_and_callbacks():
    """Usage adds up; on_turn_start, on_response and on_stop are called"""
    seen = {"start": 0, "resp": 0}

    def on_turn_start(messages):
        seen["start"] += 1

    def on_response(response):
        seen["resp"] += 1

    def on_stop(text, messages):
        return "Please double-check." if seen["resp"] == 1 else None

    r, model, ex, messages = _run([say("first"), say("second")], on_turn_start=on_turn_start,
                                  on_response=on_response, on_stop=on_stop)
    check(seen == {"start": 2, "resp": 2}, "call on_turn_start before and on_response after every model call")
    check(r.turns == 2 and r.text == "second", "when on_stop returns text, append it as a user message and continue")
    check(r.usage["input_tokens"] == 20 and r.usage["output_tokens"] == 10, "add response['usage'] into usage")


def test_budget_stop():
    """on_response can end the run with an error subtype"""
    r, *_ = _run([use(("read_file", {"path": "a"}), ids=["t1"]), say("x")],
                 on_response=lambda resp: "error_max_budget_usd")
    check(r.subtype == "error_max_budget_usd", "if on_response returns a subtype, stop with that subtype")
