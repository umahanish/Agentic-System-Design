"""Intent router: picks the intent and the model tier for each request.

This starter uses keyword scoring so it runs offline and is easy to read.
A common next step (see the exercises in implementations/README.md) is a small,
fast model that returns {intent, tier, confidence} as structured output.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Intent:
    name: str
    keywords: list[str]
    tier: str = "balanced"          # "small" for simple lookups, "balanced" for multi-step tool use
    faq: bool = False               # True when answers can come from the semantic cache
    description: str = ""


@dataclass
class Route:
    intent: str
    tier: str
    confidence: float
    faq: bool = False
    scores: dict[str, int] = field(default_factory=dict)


class Router:
    def __init__(self, intents: list[Intent], default_intent: str = "general"):
        self.intents = intents
        self.default = Intent(default_intent, [], "balanced")

    def route(self, text: str) -> Route:
        lowered = text.lower()
        scores: dict[str, int] = {}
        for intent in self.intents:
            scores[intent.name] = sum(1 for k in intent.keywords if re.search(rf"\b{re.escape(k)}", lowered))
        best = max(self.intents, key=lambda i: scores[i.name], default=self.default)
        top = scores.get(best.name, 0)
        if top == 0:
            return Route(self.default.name, self.default.tier, 0.0, False, scores)
        total = sum(scores.values())
        confidence = top / total if total else 0.0
        # Low confidence goes to the stronger tier: wrong-and-cheap costs more than right-and-slower.
        tier = best.tier if confidence >= 0.6 else "balanced"
        return Route(best.name, tier, round(confidence, 2), best.faq, scores)
