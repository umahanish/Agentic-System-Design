"""Entropy: how uncertain a probability distribution is, in bits."""

from __future__ import annotations

import math
from typing import Sequence


def entropy(probs: Sequence[float]) -> float:
    """H = -sum(p log2 p). Outcomes with p = 0 add nothing (p log p -> 0)."""
    return 0.0 - sum(p * math.log2(p) for p in probs if p > 0)


def binary_entropy(p: float) -> float:
    """Entropy of a yes/no question answered yes with probability p. Peaks at 1 bit when p = 0.5."""
    return entropy([p, 1 - p])


def cross_entropy(true_index: int, probs: Sequence[float], eps: float = 1e-12) -> float:
    """Bits of surprise when the right answer is true_index: -log2 p(true). This is an LLM's training loss."""
    return -math.log2(max(probs[true_index], eps))


def softmax(scores: Sequence[float], temperature: float = 1.0) -> list[float]:
    """Turn any scores into probabilities that add up to 1. Lower temperature = sharper."""
    top = max(scores)
    exps = [math.exp((s - top) / temperature) for s in scores]
    total = sum(exps)
    return [e / total for e in exps]
