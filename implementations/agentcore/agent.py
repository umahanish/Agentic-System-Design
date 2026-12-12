"""The orchestrator: one request in, one checked answer out.

    input guard -> semantic cache -> router -> agent loop (model <-> tool gateway) -> output guard

Read this file next to assets/request-lifecycle.svg.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any

from .audit import AuditLog, new_trace_id
from .cache import SemanticCache
from .config import Settings
from .domain import Domain
from .guardrails import InputGuard, OutputGuard
from .hitl import ApprovalQueue
from .policy import Policy
from .router import Router
from .tools import Session, ToolContext, ToolRegistry


@dataclass
class AgentResult:
    text: str
    trace_id: str
    status: str                      # answered, cached, blocked, escalated, refused, budget_exhausted
    intent: str = ""
    model: str = ""
    steps: int = 0
    tools_called: list[str] = field(default_factory=list)
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0


class Agent:
    def __init__(self, domain: Domain, llm: Any, settings: Settings | None = None,
                 approvals: ApprovalQueue | None = None, audit: AuditLog | None = None):
        self.domain = domain
        self.llm = llm
        self.settings = settings or Settings()
        self.audit = audit or AuditLog(None)
        self.approvals = approvals or ApprovalQueue("deny")
        self.input_guard = InputGuard(domain.input_rules, self.settings.max_input_chars)
        self.output_guard = OutputGuard(domain.output_rules)
        self.router = Router(domain.intents)
        self.cache = SemanticCache()
        self.cache.seed(domain.faq)
        self.registry = ToolRegistry(domain.tools, Policy(domain.policy_rules), self.approvals, self.audit)
        self.tool_specs = self.registry.to_api()

    def new_session(self) -> Session:
        return Session(user_id=self.domain.user_id)

    def run(self, user_text: str, session: Session) -> AgentResult:
        start = time.time()
        trace = new_trace_id()
        self.audit.event(trace, "request", domain=self.domain.name, chars=len(user_text))

        def finish(result: AgentResult) -> AgentResult:
            result.latency_ms = int((time.time() - start) * 1000)
            self.audit.event(trace, "response", status=result.status, intent=result.intent, model=result.model,
                             steps=result.steps, tools=result.tools_called, latency_ms=result.latency_ms,
                             input_tokens=result.input_tokens, output_tokens=result.output_tokens)
            return result

        # 1. Input guardrails: red flags, injection, PII tokenization.
        g = self.input_guard.check(user_text, session.vault)
        self.audit.event(trace, "input_guard", action=g.action, reason=g.reason, pii=g.pii_found)
        if g.action == "escalate":
            return finish(AgentResult(g.message, trace, "escalated"))
        if g.action == "block":
            return finish(AgentResult(g.message, trace, "blocked"))
        text = g.text

        # 2. Router picks intent and model tier.
        route = self.router.route(text)
        self.audit.event(trace, "route", intent=route.intent, tier=route.tier, confidence=route.confidence)

        # 3. Semantic cache, only for FAQ-type intents.
        if route.faq:
            hit = self.cache.get(text)
            self.audit.event(trace, "cache", hit=hit is not None)
            if hit:
                return finish(AgentResult(hit, trace, "cached", route.intent, "cache"))

        model = self.settings.fast_model if route.tier == "small" else self.settings.agent_model
        effort = self.settings.fast_effort if route.tier == "small" else self.settings.effort

        # 4. The agent loop. History is append-only: we never edit earlier turns.
        turn_start = len(session.messages)
        session.messages.append({"role": "user", "content": text})
        result = AgentResult("", trace, "answered", route.intent, model)
        ctx = ToolContext(session, trace)
        answer = ""
        for step in range(1, self.settings.max_steps + 1):
            result.steps = step
            response = self.llm.create(model=model, system=self.domain.system_prompt,
                                       messages=session.messages, tools=self.tool_specs, effort=effort)
            usage = getattr(response, "usage", None)
            result.input_tokens += getattr(usage, "input_tokens", 0) or 0
            result.output_tokens += getattr(usage, "output_tokens", 0) or 0
            self.audit.event(trace, "model_call", step=step, model=getattr(response, "model", model),
                             stop_reason=response.stop_reason)

            if response.stop_reason == "refusal":
                details = getattr(response, "stop_details", None)
                self.audit.event(trace, "refusal", category=getattr(details, "category", None))
                del session.messages[turn_start:]  # drop the refused turn so the conversation can continue
                result.status = "refused"
                answer = "I can't help with that request. A member of our team can help if you need more."
                break

            # Keep every block (text, thinking, tool_use) exactly as returned.
            session.messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "pause_turn":
                continue

            if response.stop_reason == "tool_use":
                results = []
                for block in response.content:
                    if getattr(block, "type", None) != "tool_use":
                        continue
                    outcome = self.registry.execute(block.name, dict(block.input), ctx)
                    result.tools_called.append(block.name if outcome.status in ("ok", "duplicate")
                                               else f"{block.name}:{outcome.status}")
                    tool_result: dict[str, Any] = {"type": "tool_result", "tool_use_id": block.id,
                                                   "content": outcome.content}
                    if outcome.is_error:
                        tool_result["is_error"] = True
                    results.append(tool_result)
                session.messages.append({"role": "user", "content": results})
                continue

            answer = "".join(getattr(b, "text", "") for b in response.content if getattr(b, "type", None) == "text")
            if response.stop_reason == "max_tokens":
                answer += "\n\n(My answer was cut short. Ask me to continue.)"
            break
        else:
            result.status = "budget_exhausted"
            answer = "I couldn't finish this in the steps I'm allowed. I've passed it to a member of our team."

        # 5. Output guardrails.
        out = self.output_guard.check(answer)
        self.audit.event(trace, "output_guard", action=out.action, reason=out.reason)
        result.text = out.text
        if out.action == "block":
            result.status = "blocked_output"
        elif route.faq and result.status == "answered" and not result.tools_called:
            self.cache.put(text, result.text)  # next similar FAQ is answered without a model call
        return finish(result)
