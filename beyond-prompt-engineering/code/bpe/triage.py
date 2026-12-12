"""IT ticket triage: the same steps as the n8n and Power Automate workflows in stage 2.

    ticket -> redact PII -> classify (rules or Claude) -> route -> respond

The rules classifier is deliberately simple and readable. It is the "no API key"
path and the baseline that the Claude classifier must beat in stage 4.
The n8n workflow's Code nodes contain the same rules in JavaScript;
tests/test_course.py checks that both give the same answers.
"""

from __future__ import annotations

import datetime as dt
import json
from typing import Any

from . import kb, pii

CATEGORIES = ["network", "identity", "hardware", "software", "security", "change", "service_outage", "other"]
TEAMS = {
    "network": "Network team",
    "identity": "Identity team",
    "hardware": "End-user computing",
    "software": "Software asset management",
    "security": "Security Operations Centre",
    "change": "Change advisory board",
    "service_outage": "Major incident manager",
    "other": "Service desk",
}

TRIAGE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": CATEGORIES},
        "priority": {"type": "string", "enum": ["P1", "P2", "P3", "P4"]},
        "summary": {"type": "string"},
        "reason": {"type": "string"},
    },
    "required": ["category", "priority", "summary", "reason"],
    "additionalProperties": False,
}

TRIAGE_PROMPT = """You triage IT service desk tickets for Orbit Systems (a fictional company).
Use the incident priority matrix:
P1 critical: a business service is down for many users. P2 high: degraded for many users, or any security incident (phishing, malware, data exposure).
P3 medium: one user cannot work. P4 low: a question or a request.
Security incidents are always category "security" and at least P2.
Personal data in the ticket has been replaced with tokens like <EMAIL_1>. Never try to guess the real values.
Return only the JSON object."""


def classify_rules(text: str) -> dict[str, str]:
    t = text.lower()
    many = any(w in t for w in ["whole", "nobody", "all users", "entire", "everyone", "people affected", "all remote"])
    if any(w in t for w in ["phishing", "malware", "virus", "suspicious", "card number", "data loss", "leak"]):
        return {"category": "security", "priority": "P2", "reason": "security keywords"}
    if "down" in t and many:
        return {"category": "service_outage", "priority": "P1", "reason": "service down for many users"}
    if "vpn" in t:
        return {"category": "network", "priority": "P2" if many else "P3", "reason": "VPN problem"}
    if any(w in t for w in ["locked", "password", "sign in", "mfa"]):
        return {"category": "identity", "priority": "P3", "reason": "account access"}
    if any(w in t for w in ["laptop", "battery", "screen", "keyboard"]):
        return {"category": "hardware", "priority": "P4", "reason": "device request"}
    if any(w in t for w in ["install", "software", "licence", "license"]):
        return {"category": "software", "priority": "P4", "reason": "software request"}
    if any(w in t for w in ["change", "config", "deploy", "approval"]):
        return {"category": "change", "priority": "P4", "reason": "change question"}
    return {"category": "other", "priority": "P4", "reason": "no rule matched"}


def classify_llm(llm, text: str) -> dict[str, str]:
    from .llm import text_of

    resp = llm.create(system=TRIAGE_PROMPT, messages=[{"role": "user", "content": f"<ticket>\n{text}\n</ticket>"}],
                      max_tokens=1000, json_schema=TRIAGE_SCHEMA)
    return json.loads(text_of(resp))


def in_change_freeze(day: dt.date) -> bool:
    return (day.month == 12 and day.day >= 15) or (day.month == 1 and day.day <= 5)


def route(result: dict[str, str]) -> str:
    if result["priority"] == "P1":
        return "page_on_call"
    if result["category"] == "security":
        return "notify_soc"
    return "team_queue"


def triage(ticket: dict[str, str], llm=None, today: dt.date | None = None) -> dict[str, Any]:
    raw = f"{ticket['subject']}\n{ticket['body']}"
    safe_text, _ = pii.redact(raw)
    found = pii.kinds(raw)
    result = classify_llm(llm, safe_text) if llm is not None else classify_rules(safe_text)
    result.setdefault("summary", ticket["subject"])
    action = route(result)
    out: dict[str, Any] = {
        "id": ticket["id"],
        "category": result["category"],
        "priority": result["priority"],
        "team": TEAMS.get(result["category"], "Service desk"),
        "route": action,
        "pii_found": found,
        "redacted_text": safe_text,
        "reason": result.get("reason", ""),
    }
    # Self-service: for low-priority questions, suggest the matching policy as a draft reply.
    if result["priority"] == "P4":
        hits = kb.search(safe_text, k=1)
        if hits:
            out["draft_reply"] = f"{hits[0].text} {hits[0].cite}"
            out["needs_human_review"] = True  # a person approves before the reply goes out
    if result["category"] == "change" and in_change_freeze(today or dt.date.today()):
        out["note"] = "Change freeze (Dec 15 to Jan 5): only emergency changes."
    return out
