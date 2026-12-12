"""A tiny semantic cache.

Production caches compare embeddings (vector similarity). To keep this starter
dependency-free we compare normalized word sets (Jaccard similarity). The rules
around the cache are the part to learn, and they are the same:

- only non-personal, approved answers go in
- a hit must be similar enough AND not expired
- every hit is logged so you can measure the hit rate
"""

from __future__ import annotations

import re
import time
from dataclasses import dataclass

STOPWORDS = {
    "a", "an", "the", "is", "are", "do", "does", "you", "your", "i", "my", "me", "to", "of", "for",
    "what", "when", "how", "can", "please", "and", "or", "in", "on", "at", "it", "be", "with", "about",
}


def _stem(word: str) -> str:
    # A very small stemmer so "opening hours" and "open hour" compare equal.
    for suffix in ("ing", "es", "s"):
        if word.endswith(suffix) and len(word) > len(suffix) + 2:
            return word[: -len(suffix)]
    return word


def _words(text: str) -> set[str]:
    return {_stem(w) for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in STOPWORDS}


def similarity(a: str, b: str) -> float:
    wa, wb = _words(a), _words(b)
    if not wa or not wb:
        return 0.0
    return len(wa & wb) / len(wa | wb)


@dataclass
class CacheEntry:
    question: str
    answer: str
    expires_at: float


class SemanticCache:
    def __init__(self, threshold: float = 0.5, ttl_seconds: int = 24 * 3600):
        self.threshold = threshold
        self.ttl = ttl_seconds
        self.entries: list[CacheEntry] = []
        self.hits = 0
        self.misses = 0

    def seed(self, faq: dict[str, str]) -> None:
        for q, a in faq.items():
            self.put(q, a)

    def get(self, question: str) -> str | None:
        now = time.time()
        best, best_score = None, 0.0
        for e in self.entries:
            if e.expires_at < now:
                continue
            score = similarity(question, e.question)
            if score > best_score:
                best, best_score = e, score
        if best and best_score >= self.threshold:
            self.hits += 1
            return best.answer
        self.misses += 1
        return None

    def put(self, question: str, answer: str) -> None:
        if re.search(r"\[(EMAIL|CARD|SSN|PHONE|ACCT)_\d+\]", question + answer):
            return  # never cache anything that held personal data
        self.entries.append(CacheEntry(question, answer, time.time() + self.ttl))
