"""Lab 1: repeated sampling. Work out coverage, how many attempts a target needs, and what they cost."""

import math


def coverage(p: float, k: int) -> float:
    """Chance that at least one of k independent attempts is right: 1 - (1 - p)^k.
    Example: coverage(0.25, 4) -> 0.6836"""
    return 1 - (1 - p) ** k


def samples_needed(p: float, target: float) -> int:
    """Smallest k with coverage(p, k) >= target (p between 0 and 1, target below 1).
    Example: samples_needed(0.25, 0.9) -> 9"""
    k = 1
    while coverage(p, k) < target:
        k += 1
    return k


def attempts_cost(k: int, tokens_per_attempt: int, dollars_per_million_tokens: float) -> float:
    """Dollars for k attempts of tokens_per_attempt tokens each.
    Example: attempts_cost(8, 2000, 15.0) -> 0.24"""
    return k * tokens_per_attempt * dollars_per_million_tokens / 1_000_000


def k_for_budget(dollars: float, tokens_per_attempt: int, dollars_per_million_tokens: float) -> int:
    """Most attempts that fit in a budget (round down).
    Example: k_for_budget(1.0, 2000, 15.0) -> 33"""
    return math.floor(dollars / attempts_cost(1, tokens_per_attempt, dollars_per_million_tokens) + 1e-9)
