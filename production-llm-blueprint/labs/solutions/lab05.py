"""Lab 5 (step 10): layered guardrails. Several checks look at each prompt and each answer. The strictest
verdict wins, card numbers are masked, and a check that fails or times out blocks the request
(fail closed) instead of letting it through."""

import re

ORDER = {"allow": 0, "redact": 1, "block": 2}
CARD = re.compile(r"(?<![\d])(?:\d[ -]?){12,18}\d(?![\d])")


def luhn_ok(digits: str) -> bool:
    """True when a string of digits passes the Luhn checksum that card numbers use.
    Example: luhn_ok("4111111111111111") -> True"""
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return len(digits) > 0 and total % 10 == 0


def redact_cards(text: str) -> str:
    """Replace every 13 to 19 digit run (spaces or dashes allowed between digits) that passes Luhn
    with [CARD]. Other numbers, such as an order number, stay.
    Example: redact_cards("card 4111 1111 1111 1111 ok") -> "card [CARD] ok" """
    def mask(m):
        digits = re.sub(r"\D", "", m.group(0))
        return "[CARD]" if 13 <= len(digits) <= 19 and luhn_ok(digits) else m.group(0)
    return CARD.sub(mask, text)


def strictest(verdicts: list) -> str:
    """The strictest of allow < redact < block. No verdicts means allow.
    Example: strictest(["allow", "redact"]) -> "redact" """
    return max(verdicts, key=ORDER.__getitem__, default="allow")


def run_chain(text: str, checks: list, fail_closed: bool = True) -> tuple:
    """Run every (name, check) on the text. A check returns (verdict, reason) or raises.
    A check that raises gives ("block", "error:<name>") when fail_closed, and is skipped otherwise.
    Return (verdict, text_out, reasons): text_out is redact_cards(text) when the verdict is redact,
    "" when it is block, and text otherwise; reasons are the non-empty reasons in check order.
    Example: run_chain("hi", []) -> ("allow", "hi", [])"""
    verdicts, reasons = [], []
    for name, check in checks:
        try:
            verdict, reason = check(text)
        except Exception:  # noqa: BLE001 - any failure of a safety check is treated the same way
            if not fail_closed:
                continue
            verdict, reason = "block", f"error:{name}"
        verdicts.append(verdict)
        if reason:
            reasons.append(reason)
    final = strictest(verdicts)
    out = {"block": "", "redact": redact_cards(text)}.get(final, text)
    return (final, out, reasons)


def cloud_verdict(cloud: str, response: dict) -> str:
    """Turn a managed guardrail's response into block or allow.
      aws:   ApplyGuardrail, action == "GUARDRAIL_INTERVENED" -> block
      azure: Prompt Shields, userPromptAnalysis.attackDetected or any documentsAnalysis[].attackDetected -> block
      gcp:   Model Armor, sanitizationResult.filterMatchState == "MATCH_FOUND" -> block
    Anything else, including an unknown cloud, is block: when in doubt, fail closed.
    Example: cloud_verdict("aws", {"action": "NONE"}) -> "allow" """
    if cloud == "aws":
        return "block" if response.get("action") != "NONE" else "allow"
    if cloud == "azure":
        hits = [response.get("userPromptAnalysis", {}).get("attackDetected", False)]
        hits += [d.get("attackDetected", False) for d in response.get("documentsAnalysis", [])]
        return "block" if any(hits) or "userPromptAnalysis" not in response else "allow"
    if cloud == "gcp":
        state = response.get("sanitizationResult", {}).get("filterMatchState")
        return "allow" if state == "NO_MATCH_FOUND" else "block"
    return "block"
