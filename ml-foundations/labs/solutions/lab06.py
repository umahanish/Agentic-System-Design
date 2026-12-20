"""Lab 6: entropy. Measure a router's doubt and the surprise of the right answer."""

import math


def entropy(probs: list) -> float:
    """H = -sum(p log2 p) in bits. Skip p = 0 (its term is 0, but log2(0) is an error).
    Example: entropy([0.25, 0.25, 0.25, 0.25]) -> 2.0"""
    return 0.0 - sum(p * math.log2(p) for p in probs if p > 0)


def binary_entropy(p: float) -> float:
    """Entropy of a yes/no outcome with P(yes) = p.
    Example: binary_entropy(0.5) -> 1.0; binary_entropy(1.0) -> 0.0"""
    return entropy([p, 1 - p])


def cross_entropy_bits(true_index: int, probs: list) -> float:
    """-log2 of the probability the model gave the right answer.
    Example: cross_entropy_bits(1, [0.5, 0.25, 0.25]) -> 2.0"""
    return -math.log2(probs[true_index])


def should_ask_person(probs: list, max_bits: float) -> bool:
    """True when the router's entropy is above max_bits (exactly at the limit is fine).
    Example: should_ask_person([0.5, 0.5], 1.0) -> False"""
    return entropy(probs) > max_bits
