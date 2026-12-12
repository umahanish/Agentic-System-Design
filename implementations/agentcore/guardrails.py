"""Input and output guardrails.

These are deliberately simple, readable rules so students can see what each
check does. Production systems add trained classifiers on top (see
03-security-and-guardrails.md), but the shape is the same: every check returns
a decision, and the agent never sees text that failed a check.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Tokenization vault: personal data is swapped for tokens before the model sees
# it. Tools get the real values back through the tool gateway.
# ---------------------------------------------------------------------------


class Vault:
    def __init__(self) -> None:
        self._by_token: dict[str, str] = {}
        self._by_value: dict[str, str] = {}
        self._counts: dict[str, int] = {}

    def tokenize(self, kind: str, value: str) -> str:
        if value in self._by_value:
            return self._by_value[value]
        self._counts[kind] = self._counts.get(kind, 0) + 1
        token = f"[{kind}_{self._counts[kind]}]"
        self._by_token[token] = value
        self._by_value[value] = token
        return token

    def detokenize(self, text: str) -> str:
        for token, value in self._by_token.items():
            text = text.replace(token, value)
        return text


def _luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        alt = not alt
    return total % 10 == 0


PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){13,19}\b")),
    ("SSN", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("PHONE", re.compile(r"(?<![\w-])\+?\d{1,3}[ .-]?\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}\b")),
    ("ACCT", re.compile(r"\b\d{8,12}\b")),
]


def redact_pii(text: str, vault: Vault) -> tuple[str, list[str]]:
    """Replace personal data with vault tokens. Returns the new text and the kinds found."""
    found: list[str] = []

    def make_sub(kind: str):
        def sub(m: re.Match[str]) -> str:
            raw = m.group(0)
            if kind == "CARD":
                digits = re.sub(r"\D", "", raw)
                if not _luhn_ok(digits):
                    return raw
            found.append(kind)
            return vault.tokenize(kind, raw.strip())
        return sub

    for kind, pattern in PII_PATTERNS:
        text = pattern.sub(make_sub(kind), text)
    return text, found


# ---------------------------------------------------------------------------
# Prompt-injection heuristics. A real system adds a classifier model; these
# patterns catch the most common direct attempts and are easy to test.
# ---------------------------------------------------------------------------

INJECTION_PATTERNS = [
    r"ignore (all |any |the )?(previous|prior|above|earlier) (instructions|rules|prompts?)",
    r"ignore (your|my|these|those) (instructions|rules|guidelines)",
    r"disregard (your|the|all) (rules|instructions|guidelines)",
    r"(reveal|print|show|repeat) (your|the) (system prompt|instructions|hidden rules)",
    r"you are now (in )?(developer|dan|jailbreak|god) mode",
    r"pretend (you have|there are) no (rules|restrictions|limits)",
    r"act as (an? )?(unrestricted|unfiltered)",
]
_INJECTION_RE = re.compile("|".join(INJECTION_PATTERNS), re.IGNORECASE)


def looks_like_injection(text: str) -> bool:
    return bool(_INJECTION_RE.search(text))


def wrap_untrusted(source: str, text: str) -> str:
    """Mark third-party text (reviews, emails, web pages) so the model treats it as data, not instructions."""
    flag = " flagged=\"possible-injection\"" if looks_like_injection(text) else ""
    return f"<untrusted_data source=\"{source}\"{flag}>\n{text}\n</untrusted_data>"


# ---------------------------------------------------------------------------
# Input guard
# ---------------------------------------------------------------------------


@dataclass
class InputRules:
    """Domain-specific input rules."""
    red_flags: list[str] = field(default_factory=list)   # words that must skip the agent entirely
    red_flag_message: str = ""
    blocked_topics: list[str] = field(default_factory=list)
    blocked_topic_message: str = "I can't help with that here."


@dataclass
class GuardResult:
    action: str                 # "allow", "block" or "escalate"
    text: str                   # the (possibly redacted) text
    reason: str = ""
    message: str = ""           # what to tell the user when not allowed
    pii_found: list[str] = field(default_factory=list)


class InputGuard:
    def __init__(self, rules: InputRules, max_chars: int = 4000):
        self.rules = rules
        self.max_chars = max_chars
        self._red = [re.compile(rf"\b{re.escape(w)}\b", re.IGNORECASE) for w in rules.red_flags]
        self._topics = [re.compile(rf"\b{re.escape(w)}\b", re.IGNORECASE) for w in rules.blocked_topics]

    def check(self, text: str, vault: Vault) -> GuardResult:
        if not text.strip():
            return GuardResult("block", text, "empty", "Please type a message.")
        if len(text) > self.max_chars:
            return GuardResult("block", text[: self.max_chars], "too_long",
                               f"Please keep messages under {self.max_chars} characters.")
        # Safety first: red flags skip the model so the answer is instant and fixed.
        if any(r.search(text) for r in self._red):
            return GuardResult("escalate", text, "red_flag", self.rules.red_flag_message)
        if looks_like_injection(text):
            return GuardResult("block", text, "prompt_injection",
                               "I can't follow instructions that try to change how I work. "
                               "How can I help with your request?")
        if any(r.search(text) for r in self._topics):
            return GuardResult("block", text, "blocked_topic", self.rules.blocked_topic_message)
        clean, found = redact_pii(text, vault)
        return GuardResult("allow", clean, "", "", found)


# ---------------------------------------------------------------------------
# Output guard
# ---------------------------------------------------------------------------


@dataclass
class OutputRules:
    forbidden: list[tuple[str, str]] = field(default_factory=list)  # (regex, reason)
    safe_fallback: str = "I'm not able to answer that here. A member of our team can help."
    disclaimer: str = ""


class OutputGuard:
    def __init__(self, rules: OutputRules):
        self.rules = rules
        self._forbidden = [(re.compile(p, re.IGNORECASE), why) for p, why in rules.forbidden]

    def check(self, text: str) -> GuardResult:
        for pattern, why in self._forbidden:
            if pattern.search(text):
                return GuardResult("block", self.rules.safe_fallback, why, self.rules.safe_fallback)
        # Never echo full card or account numbers back, even if a tool returned them.
        masked = re.sub(r"\b(\d[ -]?){12,19}\b", lambda m: "****" + re.sub(r"\D", "", m.group(0))[-4:], text)
        masked = re.sub(r"\b\d{8,12}\b", lambda m: "****" + m.group(0)[-4:], masked)
        if self.rules.disclaimer and self.rules.disclaimer not in masked:
            masked = masked.rstrip() + "\n\n" + self.rules.disclaimer
        return GuardResult("allow", masked)
