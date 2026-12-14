"""Lab 10: a clinical STE rewriter agent. The zero-token checks, the retry router (circuit breaker) and the
prompt-cache saving."""

import re

ABBREVIATIONS = ("e.g.", "i.e.", "vs.", "approx.", "dr.", "mr.", "mrs.", "ms.", "prof.", "fig.")
END = "__end__"


def split_sentences(text: str) -> list[str]:
    """Split text into sentences. A sentence ends at ".", "!" or "?" followed by a space and then a capital
    letter or a digit. A dot inside a number ("2.5 mg") is not followed by a space, so it never ends a sentence,
    and the dot of an abbreviation in ABBREVIATIONS ("Dr. Patel", "e.g. with food") never does either.
    "Give 2.5 mg daily. Stop before surgery." -> ["Give 2.5 mg daily.", "Stop before surgery."]"""
    out, start = [], 0
    for m in re.finditer(r"[.!?]\s+(?=[A-Z0-9])", text):
        last_word = text[start:m.start() + 1].split()[-1].lower()
        if last_word in ABBREVIATIONS:
            continue
        out.append(text[start:m.start() + 1].strip())
        start = m.end()
    if text[start:].strip():
        out.append(text[start:].strip())
    return out


def banned_forms(word: str) -> list[str]:
    """The forms of a banned word that the linter must catch, sorted. A phrase with a space has one form.
    A word that ends in "e" drops it before "ing" and adds "s" and "d": evaluate, evaluated, evaluates, evaluating.
    A word that ends in s, x, ch or sh adds "es": assess, assessed, assesses, assessing.
    Any other word adds "s", "ed" and "ing": administer, administered, administering, administers."""
    if " " in word:
        return [word]
    if word.endswith("e"):
        forms = {word, word + "s", word + "d", word[:-1] + "ing"}
    elif word.endswith(("s", "x", "ch", "sh")):
        forms = {word, word + "es", word + "ed", word + "ing"}
    else:
        forms = {word, word + "s", word + "ed", word + "ing"}
    return sorted(forms)


def missing_terms(draft: str, terms: list[str]) -> list[str]:
    """The protected terms the draft does not contain, in the order given. Ignore case and extra spaces:
    "the Study  Drug" contains "study drug"."""
    text = " ".join(draft.lower().split())
    return [t for t in terms if " ".join(t.lower().split()) not in text]


def grounded_terms(terms: list[str], source: str) -> list[str]:
    """Keep only the terms that appear in the source text (ignore case and extra spaces), in order, and drop
    repeats (a repeat is the same term in another case). A term the model made up must not be protected."""
    src = " ".join(source.lower().split())
    seen, out = set(), []
    for term in terms:
        key = " ".join(term.lower().split())
        if key and key in src and key not in seen:
            seen.add(key)
            out.append(term)
    return out


def route_after_linter(state: dict, max_attempts: int = 3) -> str:
    """Where the graph goes after the linter: the circuit breaker. state has "status" and "attempts" (drafts
    written so far). "approved" -> END (the string "__end__"), even on the last draft. "passed_linter" -> "audit"
    (the graph with an audit node), even on the last draft. Not passed: "rewriter" while attempts < max_attempts
    (retries left), else "human_review" (the breaker opens)."""
    if state.get("status") == "approved":
        return END
    if state.get("status") == "passed_linter":
        return "audit"
    if state.get("attempts", 0) >= max_attempts:
        return "human_review"
    return "rewriter"


def cache_saving_usd(prefix_tokens: int, calls: int, input_price: float, write_price: float,
                     read_price: float, min_cacheable: int = 512) -> float:
    """USD saved by caching a system prompt of prefix_tokens across `calls` calls. Prices are USD per million tokens.
    Without caching every call pays input_price for the prefix. With caching the first call pays write_price
    and each later call pays read_price. A prefix shorter than min_cacheable is never cached: the saving is 0.
    The result is negative when the cache write costs more than it saves (one call)."""
    if prefix_tokens < min_cacheable or calls <= 0:
        return 0.0
    uncached = calls * prefix_tokens * input_price
    cached = prefix_tokens * write_price + (calls - 1) * prefix_tokens * read_price
    return (uncached - cached) / 1e6
