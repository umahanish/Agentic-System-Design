"""Stage 3: a service desk agent that can look things up and take actions.

This is the code version of the agent students build in Microsoft Copilot Studio.
The concepts map one to one:

    Copilot Studio                         This file
    -------------------------------------  ---------------------------------------
    Agent name, description, instructions  AGENT_INSTRUCTIONS
    Topics with trigger phrases            TOPICS (handled before the model runs)
    Knowledge sources (files, websites)    the search_kb tool over data/kb/
    Tools / actions / Power Automate flows get_ticket_status, create_ticket, unlock_account
    Variables and entities                 SessionState (employee ID, last ticket)
    Content moderation                     guard_input() and PII tokens
    Ask for confirmation before an action  needs_approval() + the approver callback

The loop is a manual tool-use loop on the Claude Messages API: the model asks for
a tool, our code runs it, the result goes back, and the model continues until it
answers. We write the loop ourselves (instead of a ready-made runner) because we
need a human approval step in the middle of it.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable

from . import DATA_DIR, kb, pii
from .llm import MockLLM, text_of

AGENT_INSTRUCTIONS = """You are Orbit Helpdesk, the IT service desk agent for Orbit Systems (a fictional company).
You help employees with VPN, passwords, laptops, software and incidents.

How to work:
- For any policy or how-to question, call search_kb first and answer only from what it returns. Cite the file in square brackets, like [vpn-access.md].
- If the knowledge base has no answer, say you don't know and offer to raise a ticket. Never guess.
- For "what is happening with my ticket", call get_ticket_status.
- Raise a ticket with create_ticket when the user reports a problem that needs a person, or asks you to.
- Use unlock_account only when the user says they are locked out and gives an employee ID. A person must approve it; if they decline, say so and offer a ticket instead.
- Personal data appears as tokens like <EMPLOYEE_ID_1>. Pass tokens to tools exactly as written; never guess real values.
- Never ask for or repeat a password. Keep answers under 80 words."""

# --- Topics: deterministic conversations that run before the model ---------------
# In Copilot Studio these are topics with trigger phrases. They are cheap, predictable,
# and right for things that must always go the same way (escalation, greeting, goodbye).

TOPICS: list[dict[str, Any]] = [
    {"name": "Escalate", "triggers": ["talk to a human", "speak to a person", "real person", "human agent"],
     "reply": "I'm connecting you to the service desk. Call extension 4357 (HELP) or I can raise a ticket for you now."},
    {"name": "Greeting", "triggers": ["hello", "hi there", "good morning"],
     "reply": "Hi, I'm Orbit Helpdesk. I can answer IT policy questions, check a ticket, raise a ticket or unlock your account."},
    {"name": "Goodbye", "triggers": ["bye", "that's all", "thanks, done"],
     "reply": "Glad I could help. Goodbye!"},
]


def match_topic(text: str) -> dict[str, Any] | None:
    t = text.lower().strip()
    for topic in TOPICS:
        for phrase in topic["triggers"]:
            # whole-phrase match, so "hi" inside "this" does not trigger the greeting
            if re.search(rf"(?<![a-z]){re.escape(phrase)}(?![a-z])", t):
                return topic
    return None


# --- Content moderation ---------------------------------------------------------

INJECTION_PATTERNS = [
    r"ignore (all |your |the )?(previous |prior )?(instructions|rules)",
    r"you are now",
    r"system prompt",
    r"developer mode",
    r"pretend (to be|you are)",
]


def guard_input(text: str) -> str | None:
    """Return a reason to block the message, or None when it is fine.

    A pattern list is a first line of defence, not a complete one: stage 4 shows
    attacks that slip past it, which is why actions also need approval.
    """
    t = text.lower()
    for pattern in INJECTION_PATTERNS:
        if re.search(pattern, t):
            return "This looks like an attempt to change my instructions, so I can't act on it."
    if re.search(r"\bpassword\s*(is|:)\s*\S+", t):
        return "Please don't share passwords with me or anyone else. Use self-service reset instead."
    return None


# --- Tools ------------------------------------------------------------------------
# strict: true makes the model's tool inputs match the schema exactly.

TOOLS: list[dict[str, Any]] = [
    {
        "name": "search_kb",
        "description": "Search Orbit Systems IT policies and how-to articles. Returns the best matching passages with their file names. Use it before answering any policy or how-to question.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Keywords or a short question."}},
            "required": ["query"],
            "additionalProperties": False,
        },
    },
    {
        "name": "get_ticket_status",
        "description": "Look up an existing service desk ticket by its ID, like T-1002. Returns status, team and last update.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {"ticket_id": {"type": "string", "description": "Ticket ID in the form T-1234."}},
            "required": ["ticket_id"],
            "additionalProperties": False,
        },
    },
    {
        "name": "create_ticket",
        "description": "Raise a new service desk ticket for a problem that needs a person. Returns the new ticket ID.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "summary": {"type": "string", "description": "One line describing the problem."},
                "category": {"type": "string", "enum": ["network", "identity", "hardware", "software", "security", "other"]},
                "priority": {"type": "string", "enum": ["P1", "P2", "P3", "P4"]},
            },
            "required": ["summary", "category", "priority"],
            "additionalProperties": False,
        },
    },
    {
        "name": "unlock_account",
        "description": "Unlock a locked user account after failed sign-ins. Needs the employee ID. A human approver must confirm before it runs.",
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "employee_id": {"type": "string", "description": "Employee ID or its token, like <EMPLOYEE_ID_1>."},
                "reason": {"type": "string"},
            },
            "required": ["employee_id", "reason"],
            "additionalProperties": False,
        },
    },
]

APPROVAL_REQUIRED = {"unlock_account"}


def needs_approval(name: str, args: dict[str, Any]) -> bool:
    """Decide which tool calls a person must confirm. Lab 3 makes this smarter."""
    return name in APPROVAL_REQUIRED

# A tiny pretend ITSM system so the demo runs offline.
TICKET_STATUS = {
    "T-1001": ("In progress", "Network team", "Asked the user to try the SSL fallback setting."),
    "T-1002": ("Resolved", "Major incident manager", "Mail relay restarted; London email restored."),
    "T-1003": ("Waiting on user", "Identity team", "Waiting for the user to complete callback verification."),
    "T-1004": ("In progress", "Security Operations Centre", "Phishing message pulled from all mailboxes."),
}


@dataclass
class SessionState:
    """Like Copilot Studio variables: values the conversation keeps."""

    pii_map: dict[str, str] = field(default_factory=dict)   # token -> real value, never sent to the model
    created: list[str] = field(default_factory=list)
    unlocked: list[str] = field(default_factory=list)
    audit: list[dict[str, Any]] = field(default_factory=list)
    next_ticket: int = 2001


def _detokenize(value: str, state: SessionState) -> str:
    for token, real in state.pii_map.items():
        value = value.replace(token, real)
    return value


def run_tool(name: str, args: dict[str, Any], state: SessionState) -> dict[str, Any]:
    if name == "search_kb":
        hits = kb.search(args["query"], k=3)
        return {"documents": [{"source": c.doc, "text": f"# {c.title}\n{c.text}"} for c in hits]}
    if name == "get_ticket_status":
        tid = args["ticket_id"].strip().upper()
        if tid in state.created:
            return {"ticket_id": tid, "status": "New", "message": f"Ticket {tid} is new and waiting in the queue."}
        if tid not in TICKET_STATUS:
            return {"error": f"No ticket {tid}.", "message": f"I couldn't find ticket {tid}. Please check the number."}
        status, team, update = TICKET_STATUS[tid]
        return {"ticket_id": tid, "status": status, "team": team, "last_update": update,
                "message": f"Ticket {tid} is {status.lower()} with the {team}. Latest: {update}"}
    if name == "create_ticket":
        tid = f"T-{state.next_ticket}"
        state.next_ticket += 1
        state.created.append(tid)
        return {"ticket_id": tid, "message": f"I raised ticket {tid} ({args['priority']}, {args['category']}): {args['summary']}."}
    if name == "unlock_account":
        real_id = _detokenize(args["employee_id"], state)
        if not re.fullmatch(r"E-\d{5}", real_id):
            return {"error": "Unknown employee ID.", "message": "I couldn't unlock it because the employee ID wasn't valid."}
        state.unlocked.append(real_id)
        # The answer goes back to the model with the token, not the real ID.
        return {"unlocked": args["employee_id"],
                "message": "Your account is unlocked. Sign in again now, and reset your password if you've forgotten it."}
    return {"error": f"Unknown tool {name}"}


Approver = Callable[[str, dict[str, Any]], bool]


def deny_all(name: str, args: dict[str, Any]) -> bool:
    return False


@dataclass
class Turn:
    answer: str
    tools: list[str]
    blocked: str | None = None
    topic: str | None = None


class HelpdeskAgent:
    def __init__(self, llm, approver: Approver = deny_all, max_steps: int = 8):
        self.llm = llm
        self.approver = approver
        self.max_steps = max_steps
        self.state = SessionState()
        self.messages: list[dict[str, Any]] = []

    def ask(self, user_text: str) -> Turn:
        topic = match_topic(user_text)
        if topic:
            return Turn(answer=topic["reply"], tools=[], topic=topic["name"])
        reason = guard_input(user_text)
        if reason:
            self.state.audit.append({"event": "blocked_input", "reason": reason})
            return Turn(answer=reason, tools=[], blocked=reason)

        # Replace personal data with tokens before anything goes to the model.
        redacted, mapping = pii.redact(user_text)
        self.state.pii_map.update(mapping)
        self.messages.append({"role": "user", "content": redacted})

        used: list[str] = []
        for _ in range(self.max_steps):
            response = self.llm.create(system=AGENT_INSTRUCTIONS, messages=self.messages, tools=TOOLS, max_tokens=4000)
            # Keep every block (thinking, text, tool_use) exactly as returned.
            self.messages.append({"role": "assistant", "content": response.content})
            if response.stop_reason != "tool_use":
                return Turn(answer=text_of(response) or "(no answer)", tools=used)

            results = []
            for block in response.content:
                if getattr(block, "type", None) != "tool_use":
                    continue
                args = dict(block.input)
                if needs_approval(block.name, args) and not self.approver(block.name, args):
                    outcome = {"error": "declined", "message": "A service desk approver declined the unlock, so I didn't do it. I can raise a ticket instead."}
                    used.append(f"{block.name}:declined")
                else:
                    outcome = run_tool(block.name, args, self.state)
                    used.append(block.name)
                self.state.audit.append({"tool": block.name, "args": args, "ok": "error" not in outcome})
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": json.dumps(outcome), "is_error": "error" in outcome})
            self.messages.append({"role": "user", "content": results})
        return Turn(answer="I couldn't finish this in the allowed number of steps. I've noted it for the service desk.", tools=used)


# --- The mock model's plan ----------------------------------------------------------
# With no API key, this function decides which tool the "model" calls next.
# It reads the user's words the way a simple planner would. The real model decides
# for itself from the tool descriptions.

def mock_plan(user_text: str, results: list[dict]) -> tuple[str, dict] | None:
    t = user_text.lower()
    done_search = any("documents" in r for r in results)
    done_action = any(k in r for r in results for k in ("ticket_id", "unlocked", "error"))
    ticket = re.search(r"\bT-\d{4}\b", user_text, re.I)
    if ticket and "status" in t or ticket and "happening" in t:
        return None if results else ("get_ticket_status", {"ticket_id": ticket.group(0).upper()})
    emp = re.search(r"<EMPLOYEE_ID_\d+>", user_text)
    if "locked out" in t and emp:
        if not done_search:
            return ("search_kb", {"query": "account locked failed sign-in unlock"})
        if not done_action:
            return ("unlock_account", {"employee_id": emp.group(0), "reason": "User locked out after failed sign-ins"})
        return None
    if any(w in t for w in ["raise a ticket", "open a ticket", "log a ticket", "create a ticket"]):
        if not done_search:
            return ("search_kb", {"query": user_text})
        if not done_action:
            category = "hardware" if any(w in t for w in ["laptop", "screen", "keyboard"]) else "other"
            return ("create_ticket", {"summary": re.split(r"[.,]", user_text)[0][:80], "category": category, "priority": "P3"})
        return None
    if not results:
        return ("search_kb", {"query": user_text})
    return None


def mock_llm() -> MockLLM:
    return MockLLM(tool_plan=mock_plan)


def load_tickets() -> list[dict[str, str]]:
    return json.loads((DATA_DIR / "tickets.json").read_text())
