"""The real model: Claude through the Anthropic Python SDK.

Same interface as MockModel, so you can swap it into any lab:

    model = LiveModel()                      # claude-opus-5-5 by default
    response = model.create(system=..., tools=[...], messages=[...])

Setup (you run these yourself; the labs never need them):

    pip install anthropic
    ant auth login   # or set ANTHROPIC_API_KEY

Every call costs money. run_agent.py --live prints the estimated cost after each run.

Design notes (checked against the Claude API docs, December 13, 2026):
  * claude-opus-5-5 always thinks; you cannot switch thinking off. Leave the
    `thinking` parameter out and steer depth with output_config.effort. Its
    default effort is "medium", so we set it explicitly.
  * Responses can contain thinking blocks. The harness must send every block
    back exactly as received, and must never edit earlier turns. That is why the
    loop appends response["content"] unchanged and only ever appends.
  * stop_reason can be "refusal". We opt into server-side fallbacks, so the API
    retries a refused request on a suitable model by itself.
  * Forced tool_choice ("any" or a named tool) is rejected on this model, so we
    leave tool_choice at its default ("auto").
"""

from __future__ import annotations

import os

DEFAULT_MODEL = os.environ.get("HARNESS_MODEL", "claude-opus-5-5")


class LiveModel:
    def __init__(self, model: str | None = None, effort: str = "medium", max_tokens: int = 16000,
                 client=None, fallbacks: bool = True):
        self.name = model or DEFAULT_MODEL
        self.effort = effort
        self.max_tokens = max_tokens
        self.fallbacks = fallbacks
        if client is None:
            import anthropic  # imported here so the offline labs never need the package

            client = anthropic.Anthropic()  # picks up `ant auth login` or ANTHROPIC_API_KEY
        self.client = client

    def request(self, system, tools, messages) -> dict:
        """The keyword arguments sent to the API. Split out so it can be checked offline."""
        kwargs = dict(model=self.name, max_tokens=self.max_tokens, system=system, messages=messages,
                      output_config={"effort": self.effort})
        if tools:
            kwargs["tools"] = tools
        if self.fallbacks:
            kwargs["betas"] = ["server-side-fallback-2026-07-01"]
            kwargs["fallbacks"] = "default"
        return kwargs

    def create(self, system, tools, messages, **_):
        kwargs = self.request(system, tools, messages)
        if self.fallbacks:
            resp = self.client.beta.messages.create(**kwargs)
        else:
            resp = self.client.messages.create(**kwargs)
        # model_dump keeps every field of every block (thinking blocks keep their
        # signature), so the next request sends them back unchanged.
        content = [b.model_dump(mode="json", exclude_none=True) for b in resp.content]
        usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}
        return {"content": content, "stop_reason": resp.stop_reason, "usage": usage,
                "model": getattr(resp, "model", self.name)}
