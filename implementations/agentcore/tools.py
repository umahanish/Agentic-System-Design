"""Tool registry and tool gateway.

Every tool call from the model goes through ToolRegistry.execute, which plays
the role of the tool gateway in the architecture:

  1. check the tool exists and the input matches its schema
  2. ask the policy engine whether it may run
  3. ask a human when the policy says so
  4. swap vault tokens back to real values (the model only saw tokens)
  5. run it once per idempotency key, so a retried call never pays twice
  6. wrap third-party text as untrusted, and write an audit event
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any, Callable

from .audit import AuditLog
from .guardrails import Vault
from .hitl import ApprovalQueue
from .policy import Policy

JSON_TYPES = {"string": str, "integer": int, "number": (int, float), "boolean": bool, "array": list, "object": dict}


@dataclass
class Session:
    """Per-conversation state: who the user is, their vault, history and idempotency store."""
    user_id: str
    messages: list[dict[str, Any]] = field(default_factory=list)
    vault: Vault = field(default_factory=Vault)
    done_calls: dict[str, str] = field(default_factory=dict)
    facts: dict[str, Any] = field(default_factory=dict)  # domain state, for example the current booking


@dataclass
class ToolContext:
    session: Session
    trace_id: str


@dataclass
class Tool:
    name: str
    description: str
    params: dict[str, dict[str, Any]]           # JSON Schema properties
    handler: Callable[[dict[str, Any], ToolContext], Any]
    level: str = "L0"                            # default approval level
    untrusted_fields: tuple[str, ...] = ()       # result fields that hold third-party text
    summary: Callable[[dict[str, Any]], str] | None = None  # plain words for the approver

    @property
    def writes(self) -> bool:
        return self.level != "L0"

    def to_api(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "strict": True,
            "input_schema": {
                "type": "object",
                "properties": self.params,
                "required": list(self.params),
                "additionalProperties": False,
            },
        }


@dataclass
class ToolOutcome:
    content: str
    is_error: bool = False
    status: str = "ok"     # ok, error, denied, declined, duplicate


class ToolRegistry:
    def __init__(self, tools: list[Tool], policy: Policy, approvals: ApprovalQueue, audit: AuditLog):
        self.tools = {t.name: t for t in tools}
        self.policy = policy
        self.approvals = approvals
        self.audit = audit

    def to_api(self) -> list[dict[str, Any]]:
        # Sorted, so the tool list is byte-identical on every request and the prompt cache keeps working.
        return [self.tools[name].to_api() for name in sorted(self.tools)]

    def _validate(self, tool: Tool, data: dict[str, Any]) -> str | None:
        for key, spec in tool.params.items():
            if key not in data:
                return f"missing field '{key}'"
            expected = JSON_TYPES.get(spec.get("type", "string"))
            if expected and not isinstance(data[key], expected):
                return f"field '{key}' should be {spec.get('type')}"
            if "enum" in spec and data[key] not in spec["enum"]:
                return f"field '{key}' must be one of {spec['enum']}"
        extra = set(data) - set(tool.params)
        if extra:
            return f"unexpected fields {sorted(extra)}"
        return None

    def execute(self, name: str, tool_input: dict[str, Any], ctx: ToolContext) -> ToolOutcome:
        trace = ctx.trace_id
        tool = self.tools.get(name)
        if tool is None:
            self.audit.event(trace, "tool_unknown", tool=name)
            return ToolOutcome(f"Error: there is no tool called {name}.", True, "error")

        problem = self._validate(tool, tool_input)
        if problem:
            self.audit.event(trace, "tool_invalid_input", tool=name, problem=problem)
            return ToolOutcome(f"Error: {problem}. Fix the input and try again.", True, "error")

        decision = self.policy.decide(name, tool.level, tool_input, ctx.session)
        self.audit.event(trace, "policy_decision", tool=name, action=decision.action, level=decision.level,
                         reason=decision.reason)
        if decision.action == "deny":
            return ToolOutcome(f"Not allowed: {decision.reason}. Tell the user plainly and offer the next best step.",
                               True, "denied")

        # Idempotency: the same write with the same input runs once per session.
        key = hashlib.sha256(json.dumps([name, tool_input], sort_keys=True).encode()).hexdigest()[:16]
        if tool.writes and key in ctx.session.done_calls:
            self.audit.event(trace, "tool_duplicate", tool=name, idempotency_key=key)
            return ToolOutcome(ctx.session.done_calls[key], False, "duplicate")

        if decision.action == "approve":
            summary = tool.summary(tool_input) if tool.summary else f"{name} with {tool_input}"
            req = self.approvals.request(name, tool_input, decision.level, decision.approver, decision.reason,
                                         ctx.session.vault.detokenize(summary))
            self.audit.event(trace, "approval", tool=name, request_id=req.id, level=req.level,
                             approver=req.approver, status=req.status, decided_by=req.decided_by)
            if req.status != "approved":
                who = "The user" if decision.approver == "user" else "The staff approver"
                return ToolOutcome(f"{who} did not approve this step, so it was not done. "
                                   "Do not try again unless the user asks.", True, "declined")

        real_input = json.loads(ctx.session.vault.detokenize(json.dumps(tool_input)))
        try:
            result = tool.handler(real_input, ctx)
        except Exception as exc:  # tools fail; the agent should see a clear message, not a stack trace
            self.audit.event(trace, "tool_error", tool=name, error=str(exc))
            return ToolOutcome(f"Error: {exc}", True, "error")

        if isinstance(result, dict):
            for f in tool.untrusted_fields:
                if f in result:
                    result[f] = _wrap_field(f, result[f])
        content = json.dumps(result, default=str)
        if tool.writes:
            ctx.session.done_calls[key] = content
        self.audit.event(trace, "tool_call", tool=name, level=decision.level, idempotency_key=key, ok=True)
        return ToolOutcome(content)


def _wrap_field(field_name: str, value: Any) -> Any:
    from .guardrails import wrap_untrusted
    if isinstance(value, str):
        return wrap_untrusted(field_name, value)
    if isinstance(value, list):
        return [_wrap_field(field_name, v) for v in value]
    if isinstance(value, dict):
        return {k: _wrap_field(field_name, v) for k, v in value.items()}
    return value
