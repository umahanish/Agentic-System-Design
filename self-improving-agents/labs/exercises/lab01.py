"""Exercise for lab 1: repeated sampling. Work out coverage, how many attempts a target needs, and what they cost."""

import math


def coverage(p: float, k: int) -> float:
    """Chance that at least one of k independent attempts is right: 1 - (1 - p)^k.
    Example: coverage(0.25, 4) -> 0.6836"""
    raise NotImplementedError("TODO: write coverage()")


def samples_needed(p: float, target: float) -> int:
    """Smallest k with coverage(p, k) >= target (p between 0 and 1, target below 1).
    Example: samples_needed(0.25, 0.9) -> 9"""
    raise NotImplementedError("TODO: write samples_needed()")


def attempts_cost(k: int, tokens_per_attempt: int, dollars_per_million_tokens: float) -> float:
    """Dollars for k attempts of tokens_per_attempt tokens each.
    Example: attempts_cost(8, 2000, 15.0) -> 0.24"""
    raise NotImplementedError("TODO: write attempts_cost()")


def k_for_budget(dollars: float, tokens_per_attempt: int, dollars_per_million_tokens: float) -> int:
    """Most attempts that fit in a budget (round down).
    Example: k_for_budget(1.0, 2000, 15.0) -> 33"""
    raise NotImplementedError("TODO: write k_for_budget()")
