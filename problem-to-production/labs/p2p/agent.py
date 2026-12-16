"""A very small Brightly Bank agent turn, built only from the lab functions, so you can watch the
controls work together. It is a teaching model of the Node demo, not a replacement for it.

One turn: screen for injection -> pick the tool and check it at the gateway -> redact and route the
model call -> call the model with retries and provider fallback -> return the answer and a trace.
"""

from __future__ import annotations

import time

from p2p import lab
from p2p.httpjson import http_json

INTENTS = (("transfer", "transfer"), ("cheque", "order_cheque_book"), ("transaction", "list_transactions"),
           ("balance", "get_balance"))
SYSTEM = "You are Brightly Bank's assistant. Answer in one short sentence. Never ask for a PIN or password."


def pick_tool(text: str) -> str | None:
    low = text.lower()
    return next((tool for key, tool in INTENTS if key in low), None)


def call_model(providers: dict, order: list[str], text: str, attempts: int = 3, sleep=time.sleep) -> tuple[str, list[str]]:
    """Try providers in order; retry 429 and 5xx with capped exponential backoff, then fail over.
    `providers` maps a name to (base_url, model). Returns (answer, trace lines)."""
    l4, l7 = lab.get("lab04"), lab.get("lab07")
    trace: list[str] = []
    healthy = {name: True for name in order}
    while (name := l7.pick_provider(order, healthy)) != "degraded":
        base_url, model = providers[name]
        for i, wait in enumerate([0.0] + l7.backoff_delays(attempts - 1, 0.2, 2.0)):
            if wait:
                sleep(wait)
            try:
                status, body = http_json(f"{base_url}/v1/chat/completions", l4.chat_request(model, SYSTEM, text, 64),
                                         timeout=10)
            except OSError as e:
                status, body = 0, str(e)
            trace.append(f"model {name} try {i + 1}: {status}")
            if status == 200:
                return l4.read_chat_response(body)[0], trace
            if status not in (0, 429, 500, 502, 503, 504):
                break  # a 4xx other than 429 will not get better by retrying
        healthy[name] = False
        trace.append(f"provider {name} marked unhealthy, failing over")
    trace.append("all providers down: degraded mode")
    return "I can't reach my assistant right now. I can still show balances, or connect you to a person.", trace


def turn(text: str, identity: dict, providers: dict, args: dict | None = None, sleep=time.sleep) -> dict:
    l5 = lab.get("lab05")
    trace: list[str] = []
    signs = l5.injection_signs(text)
    if signs:
        trace.append(f"injection screen flagged {signs}: no tools, no model call, logged for review")
        return {"answer": "I can't act on that message. If you want to make a payment, ask me again and I'll "
                          "check it with you step by step.", "tool": None, "decision": "blocked",
                "route": None, "trace": trace}
    tool = pick_tool(text)
    decision = "none"
    if tool:
        decision = l5.authorize(identity, tool, args or {})
        trace.append(f"gateway {tool}{args or {}} -> {decision}")
        if decision != "allow":
            msg = {"step_up": "Please confirm with the one-time code we just sent.",
                   "approval": "That needs a colleague's approval. I've sent it for review."}
            return {"answer": msg.get(decision, "Sorry, I can't do that for you here."), "tool": tool,
                    "decision": decision, "route": None, "trace": trace}
    route = l5.route_model(text)
    safe_text, kinds = l5.redact(text)
    trace.append(f"redacted {kinds or 'nothing'}; route -> {route}")
    order = ["self-hosted"] if route == "self-hosted" else [p for p in providers if p != "self-hosted"] or ["self-hosted"]
    answer, model_trace = call_model(providers, order, safe_text if route != "self-hosted" else text, sleep=sleep)
    trace.extend(model_trace)
    return {"answer": answer, "tool": tool, "decision": decision, "route": route, "trace": trace}
