"""A tiered memory for an agent: a working context with a token budget, an archive, and recall."""

from __future__ import annotations

import re

STOP = {"a", "an", "the", "and", "or", "to", "of", "on", "my", "i", "is", "it", "me", "for", "what", "was",
        "with", "that", "please", "can", "be", "your", "you", "one", "more", "thing", "again", "there", "does"}


def tokens(text: str) -> int:
    """A rough token count: one per word. Real tokenizers give about 1.3 per English word."""
    return len(text.split())


def words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9-]+", text.lower()) if w not in STOP}


def fit(messages: list[tuple[str, str]], budget: int) -> tuple[list, list]:
    """Move the oldest unpinned messages (anything but 'system') to the archive until the rest fit.
    Returns (kept, archived), each in the original order."""
    kept, archived = list(messages), []
    while sum(tokens(t) for _, t in kept) > budget:
        i = next((i for i, (role, _) in enumerate(kept) if role != "system"), None)
        if i is None:
            break
        archived.append(kept.pop(i))
    return kept, archived


def recall(archive: list[tuple[str, str]], query: str, k: int = 2) -> list[tuple[str, str]]:
    """The k archived messages that share the most words with the query (ties: the older one first)."""
    q = words(query)
    scored = [(len(q & words(t)), -i, (role, t)) for i, (role, t) in enumerate(archive)]
    scored = [s for s in scored if s[0] > 0]
    scored.sort(reverse=True)
    return [m for _, _, m in scored[:k]]
