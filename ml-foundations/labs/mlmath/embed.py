"""A toy embedding you can read: nine named dimensions instead of 1,024 learned ones.

A real embedding model (for example Voyage, OpenAI or an open-weight model) learns its dimensions from
billions of sentences, and nobody can name them. Here each dimension has a name, and a small word table
says how much each word points along it. The maths (cosine, nearest neighbours, PCA) is exactly the same.
"""

from __future__ import annotations

import re

DIMENSIONS = ["billing", "refund", "access", "hardware", "shipping", "security", "travel", "urgency", "politeness"]

# word -> {dimension: weight}. Synonyms point the same way, which is what makes "money back" close to "refund".
WORDS: dict[str, dict[str, float]] = {
    # billing and refunds
    "refund": {"refund": 1.0, "billing": 0.4}, "money": {"refund": 0.6, "billing": 0.4}, "back": {"refund": 0.3},
    "charge": {"billing": 0.8, "refund": 0.3}, "charged": {"billing": 0.8, "refund": 0.3},
    "twice": {"refund": 0.5, "urgency": 0.2}, "double": {"refund": 0.5}, "duplicate": {"refund": 0.5},
    "invoice": {"billing": 1.0}, "bill": {"billing": 0.9}, "payment": {"billing": 0.9},
    "card": {"billing": 0.6, "security": 0.2}, "price": {"billing": 0.7}, "subscription": {"billing": 0.8},
    "cancel": {"billing": 0.4}, "upgrade": {"billing": 0.4}, "receipt": {"billing": 0.8}, "fee": {"billing": 0.8},
    # access
    "password": {"access": 1.0, "security": 0.3}, "login": {"access": 1.0}, "log": {"access": 0.6},
    "sign": {"access": 0.6}, "locked": {"access": 0.9, "urgency": 0.2}, "account": {"access": 0.6, "billing": 0.2},
    "reset": {"access": 0.8}, "mfa": {"access": 0.8, "security": 0.4}, "code": {"access": 0.5, "security": 0.2},
    "vpn": {"access": 0.9}, "username": {"access": 0.9},
    # hardware
    "laptop": {"hardware": 1.0}, "screen": {"hardware": 0.9}, "keyboard": {"hardware": 0.9},
    "battery": {"hardware": 0.9}, "printer": {"hardware": 1.0}, "broken": {"hardware": 0.6, "urgency": 0.3},
    "cracked": {"hardware": 0.8}, "charger": {"hardware": 0.9}, "monitor": {"hardware": 0.9},
    "headset": {"hardware": 0.9}, "boot": {"hardware": 0.6},
    # shipping
    "delivery": {"shipping": 1.0}, "parcel": {"shipping": 1.0}, "package": {"shipping": 0.9},
    "tracking": {"shipping": 0.9}, "shipped": {"shipping": 0.9}, "arrived": {"shipping": 0.7},
    "courier": {"shipping": 0.9}, "late": {"shipping": 0.5, "urgency": 0.3}, "order": {"shipping": 0.6, "billing": 0.3},
    "address": {"shipping": 0.6},
    # security
    "phishing": {"security": 1.0}, "suspicious": {"security": 0.9}, "hacked": {"security": 1.0, "access": 0.3},
    "virus": {"security": 0.9, "hardware": 0.2}, "fraud": {"security": 0.8, "billing": 0.3},
    # travel
    "flight": {"travel": 1.0}, "hotel": {"travel": 0.9}, "booking": {"travel": 0.8}, "trip": {"travel": 0.8},
    "visa": {"travel": 0.7},
    # urgency and politeness
    "urgent": {"urgency": 1.0}, "asap": {"urgency": 1.0}, "now": {"urgency": 0.5}, "today": {"urgency": 0.4},
    "immediately": {"urgency": 0.9}, "again": {"urgency": 0.4},
    "please": {"politeness": 1.0}, "thanks": {"politeness": 1.0}, "thank": {"politeness": 1.0},
    "hello": {"politeness": 0.6}, "hi": {"politeness": 0.6},
}

TOKEN = re.compile(r"[a-z]+")


def tokens(text: str) -> list[str]:
    """Lower-case words, letters only."""
    return TOKEN.findall(text.lower())


def embed(text: str) -> list[float]:
    """Add up the word vectors of the known words. Unknown words add nothing."""
    vec = [0.0] * len(DIMENSIONS)
    for word in tokens(text):
        if word not in WORDS and word.endswith("s"):
            word = word[:-1]  # a crude plural rule: "refunds" -> "refund"
        for dim, weight in WORDS.get(word, {}).items():
            vec[DIMENSIONS.index(dim)] += weight
    return [round(v, 6) for v in vec]


def describe(vec: list[float], top: int = 3) -> str:
    """The strongest named dimensions, for printing: 'billing 2.1, urgency 0.4'."""
    pairs = sorted(zip(DIMENSIONS, vec), key=lambda p: -p[1])
    return ", ".join(f"{d} {v:.1f}" for d, v in pairs[:top] if v > 0) or "(no known words)"
