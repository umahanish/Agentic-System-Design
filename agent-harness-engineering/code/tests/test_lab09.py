"""Lab 9 (optional): the live path. These checks make NO API calls."""

import ast
import os
from types import SimpleNamespace

from helpers import check

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class FakeBlock:
    def __init__(self, **kw):
        self.kw = kw

    def model_dump(self, mode="json", exclude_none=True):
        return {k: v for k, v in self.kw.items() if v is not None or not exclude_none}


class FakeClient:
    def __init__(self):
        self.sent = []
        outer = self

        class Messages:
            def create(self, **kwargs):
                outer.sent.append(kwargs)
                return SimpleNamespace(
                    content=[FakeBlock(type="thinking", thinking="", signature="sig"),
                             FakeBlock(type="text", text="hi", citations=None)],
                    stop_reason="end_turn", model="claude-opus-5-5",
                    usage=SimpleNamespace(input_tokens=12, output_tokens=3))

        self.messages = Messages()
        self.beta = SimpleNamespace(messages=Messages())


def test_live_request_shape():
    """LiveModel sends the right request and keeps thinking blocks for the next turn"""
    from live_model import LiveModel

    client = FakeClient()
    m = LiveModel(client=client)
    r = m.create(system="sys", tools=[{"name": "read_file", "description": "d", "input_schema": {}}],
                 messages=[{"role": "user", "content": "hi"}])
    sent = client.sent[0]
    check(sent["model"] == "claude-opus-5-5", "default to claude-opus-5-5")
    check("thinking" not in sent, "do not send a thinking parameter: Opus 5.5 always thinks")
    check(sent["output_config"] == {"effort": "medium"}, "set effort explicitly in output_config")
    check(sent.get("fallbacks") == "default" and sent.get("betas") == ["server-side-fallback-2026-07-01"],
          "opt into server-side fallbacks")
    check("tool_choice" not in sent, "leave tool_choice at auto (forced tool_choice is rejected on this model)")
    check(r["content"][0] == {"type": "thinking", "thinking": "", "signature": "sig"},
          "keep thinking blocks exactly, so the loop can send them back")
    check(r["usage"] == {"input_tokens": 12, "output_tokens": 3} and r["stop_reason"] == "end_turn", "usage")


def test_sdk_equivalent_parses():
    """sdk_equivalent.py is valid Python and uses the Agent SDK options this module teaches"""
    src = open(os.path.join(HERE, "sdk_equivalent.py")).read()
    ast.parse(src)
    for name in ("allowed_tools", "disallowed_tools", "permission_mode", "hooks", "agents", "max_turns",
                 "max_budget_usd", "HookMatcher", "AgentDefinition"):
        check(name in src, f"sdk_equivalent.py should show {name}")
