"""Exercise for lab 6: entropy. Measure a router's doubt and the surprise of the right answer."""

import math


def entropy(probs: list) -> float:
    """H = -sum(p log2 p) in bits. Skip p = 0 (its term is 0, but log2(0) is an error).
    Example: entropy([0.25, 0.25, 0.25, 0.25]) -> 2.0"""
    raise NotImplementedError("TODO: write entropy()")


def binary_entropy(p: float) -> float:
    """Entropy of a yes/no outcome with P(yes) = p.
    Example: binary_entropy(0.5) -> 1.0; binary_entropy(1.0) -> 0.0"""
    raise NotImplementedError("TODO: write binary_entropy()")


def cross_entropy_bits(true_index: int, probs: list) -> float:
    """-log2 of the probability the model gave the right answer.
    Example: cross_entropy_bits(1, [0.5, 0.25, 0.25]) -> 2.0"""
    raise NotImplementedError("TODO: write cross_entropy_bits()")


def should_ask_person(probs: list, max_bits: float) -> bool:
    """True when the router's entropy is above max_bits (exactly at the limit is fine).
    Example: should_ask_person([0.5, 0.5], 1.0) -> False"""
    raise NotImplementedError("TODO: write should_ask_person()")
