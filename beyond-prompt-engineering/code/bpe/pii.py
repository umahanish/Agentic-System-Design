"""Find and redact personal data (PII) and secrets before text reaches a model or a log.

Regex detectors are a teaching baseline. Production systems add a trained
detector (Microsoft Presidio, Google Cloud Sensitive Data Protection, Azure AI
Language PII) and keep the regexes as a fast first pass.
"""

from __future__ import annotations

import re
from dataclasses import dataclass


def _luhn_ok(number: str) -> bool:
    digits = [int(d) for d in re.sub(r"\D", "", number)]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


PATTERNS: dict[str, re.Pattern[str]] = {
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "CARD": re.compile(r"\b\d(?:[ -]?\d){12,18}\b"),
    "PHONE": re.compile(r"(?<!\w)\+?\d{1,3}[ .-]?\(?\d{3}\)?[ .-]?\d{3,4}(?:[ .-]?\d{3,4})?(?!\w)"),
    "EMPLOYEE_ID": re.compile(r"\bE-\d{5}\b"),
    "IP_ADDRESS": re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    "API_KEY": re.compile(r"\b(?:sk|pk|api|key)[-_][A-Za-z0-9_-]{16,}\b"),
    "PASSWORD_HINT": re.compile(r"(?i)\bpassword\s*(?:is|:|=)\s*\S+"),
}

# Order matters: a card number must win over the looser phone pattern.
ORDER = ["API_KEY", "PASSWORD_HINT", "EMAIL", "CARD", "EMPLOYEE_ID", "IP_ADDRESS", "PHONE"]


@dataclass
class Finding:
    kind: str
    value: str
    start: int
    end: int


def find(text: str) -> list[Finding]:
    found: list[Finding] = []
    taken: list[tuple[int, int]] = []
    for kind in ORDER:
        for m in PATTERNS[kind].finditer(text):
            if kind == "CARD" and not _luhn_ok(m.group()):
                continue
            if kind == "PHONE" and len(re.sub(r"\D", "", m.group())) < 7:
                continue
            if any(m.start() < e and s < m.end() for s, e in taken):
                continue
            found.append(Finding(kind, m.group().strip(), m.start(), m.end()))
            taken.append((m.start(), m.end()))
    return sorted(found, key=lambda f: f.start)


def redact(text: str) -> tuple[str, dict[str, str]]:
    """Replace each finding with a stable token like <EMAIL_1>. Returns the text and the token map.

    Keep the map on your side (never send it to the model) if you need to put the
    real values back into the final answer.
    """
    mapping: dict[str, str] = {}
    counters: dict[str, int] = {}
    out, last = [], 0
    for f in find(text):
        if f.value not in mapping:
            counters[f.kind] = counters.get(f.kind, 0) + 1
            mapping[f.value] = f"<{f.kind}_{counters[f.kind]}>"
        out.append(text[last:f.start])
        out.append(mapping[f.value])
        last = f.end
    out.append(text[last:])
    return "".join(out), {v: k for k, v in mapping.items()}


def kinds(text: str) -> list[str]:
    return sorted({f.kind for f in find(text)})
