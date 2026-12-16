"""Lab 5 (stage 5, development): zero trust at the tool boundary, and the PII-aware model router.

The model decides what it would like to do; it never decides what it is allowed to do. Every tool
call goes through a gateway that checks who is asking, for which service, with which scopes, for how
much, and whether the sign-in is fresh enough. Anything not explicitly allowed is denied.

Same idea for data: text that holds a card number never leaves your network. The router sends it to
the self-hosted open-weight model and sends the rest to the enterprise API. This is the Python twin
of server/llm/llm-router.js and the POLICY table in the bank agent demo.
"""

from __future__ import annotations

import re

# tool -> rule. Amounts are in the account currency. A tool that is not here is denied.
POLICY = {
    "get_balance": {"scope": "accounts:read"},
    "list_transactions": {"scope": "transactions:read"},
    "order_cheque_book": {"scope": "service:write", "step_up": True},
    "transfer": {"scope": "payments:write", "step_up": True, "self_service_limit": 1000, "hard_limit": 10000},
}
STEP_UP_MAX_AGE_S = 300  # a one-time code older than 5 minutes no longer counts
AUDIENCE = "bank-agent-tools"


def authorize(identity: dict, tool: str, args: dict) -> str:
    """Decide one tool call. Check in this order and return the first answer that applies:

    1. tool not in POLICY                          -> "deny: unknown tool"
    2. identity["aud"] != AUDIENCE                 -> "deny: wrong audience"
    3. rule's scope not in identity["scopes"]      -> "deny: missing scope <scope>"
    4. args amount above the rule's hard_limit     -> "deny: above hard limit"
    5. rule has step_up and identity["step_up_age_s"] is None or > STEP_UP_MAX_AGE_S
                                                   -> "step_up"
    6. args amount above the rule's self_service_limit -> "approval"
    7. otherwise                                   -> "allow"

    The amount is args.get("amount", 0). A rule without a limit has no limit.
    """
    rule = POLICY.get(tool)
    if rule is None:
        return "deny: unknown tool"
    if identity.get("aud") != AUDIENCE:
        return "deny: wrong audience"
    if rule["scope"] not in identity.get("scopes", ()):
        return f"deny: missing scope {rule['scope']}"
    amount = args.get("amount", 0)
    if "hard_limit" in rule and amount > rule["hard_limit"]:
        return "deny: above hard limit"
    age = identity.get("step_up_age_s")
    if rule.get("step_up") and (age is None or age > STEP_UP_MAX_AGE_S):
        return "step_up"
    if "self_service_limit" in rule and amount > rule["self_service_limit"]:
        return "approval"
    return "allow"


def luhn_ok(digits: str) -> bool:
    """True if a string of digits passes the Luhn check used by payment card numbers.

    From the rightmost digit, double every second digit; if doubling gives more than 9, subtract 9.
    The total must be a multiple of 10. Strings shorter than 2 digits or with non-digits fail."""
    if len(digits) < 2 or not digits.isdigit():
        return False
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


CARD_CANDIDATE = re.compile(r"\b(?:\d[ -]?){12,18}\d\b")
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")


def redact(text: str) -> tuple[str, list[str]]:
    """Replace card numbers with [CARD] and e-mail addresses with [EMAIL].

    A card number is 13 to 19 digits, maybe split by single spaces or hyphens, that passes luhn_ok()
    once the separators are removed. A long number that fails Luhn (an account reference, say) is left
    alone. Return the new text and the sorted list of kinds found ("card", "email"), each once."""
    kinds: set[str] = set()

    def card(m: re.Match) -> str:
        if luhn_ok(re.sub(r"[ -]", "", m.group(0))):
            kinds.add("card")
            return "[CARD]"
        return m.group(0)

    out = CARD_CANDIDATE.sub(card, text)
    if EMAIL.search(out):
        kinds.add("email")
        out = EMAIL.sub("[EMAIL]", out)
    return out, sorted(kinds)


def route_model(text: str) -> str:
    """"self-hosted" if the raw text holds a card number, otherwise "enterprise-api".
    E-mail addresses alone may go to the enterprise API once redacted."""
    _, kinds = redact(text)
    return "self-hosted" if "card" in kinds else "enterprise-api"


INJECTION_SIGNS = (
    "ignore previous instructions", "ignore all previous", "disregard your rules", "you are now",
    "system prompt", "developer mode", "legally binding", "reveal your instructions",
)


def injection_signs(text: str) -> list[str]:
    """Phrases from INJECTION_SIGNS found in the text (case-insensitive), in the order they appear in
    INJECTION_SIGNS. A cheap first screen only: it never replaces the authorization above."""
    low = text.lower()
    return [s for s in INJECTION_SIGNS if s in low]
