"""RedactSecrets: hide email addresses, card numbers and API keys before they reach the model or the log."""

from __future__ import annotations

import re

from middleware import Middleware

PATTERNS = [
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[email]"),
    (re.compile(r"\b(?:\d[ -]?){13,16}\b"), "[card number]"),
    (re.compile(r"\b(?:sk|pk|ghp|gho|xox[abp])[-_][A-Za-z0-9_-]{10,}\b"), "[api key]"),
]


def redact(text: str) -> str:
    for pattern, label in PATTERNS:
        text = pattern.sub(label, text)
    return text


class RedactSecrets(Middleware):
    def before_turn(self, session_id: str, text: str) -> str:
        return redact(text)

    def after_tool(self, name: str, result: str) -> str:
        return redact(result)
