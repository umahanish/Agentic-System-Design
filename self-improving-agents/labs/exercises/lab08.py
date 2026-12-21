"""Exercise for lab 8: long-horizon tasks. Compounding reliability, the 50% time horizon, and pairwise grading."""

import math


def chain_success(p: float, n: int) -> float:
    """Chance that all n steps succeed when each succeeds with chance p.
    Example: chain_success(0.95, 20) -> 0.3585"""
    raise NotImplementedError("TODO: write chain_success()")


def max_steps(p: float, target: float) -> int:
    """Most steps a task can have and still finish with chance >= target (p below 1).
    Example: max_steps(0.99, 0.5) -> 68"""
    raise NotImplementedError("TODO: write max_steps()")


def horizon_minutes(a: float, b: float) -> float:
    """The fitted line is P(success) = sigmoid(a * log2(minutes) + b). Return the minutes where it is 50%.
    Example: horizon_minutes(-1.0, 5.0) -> 32.0"""
    raise NotImplementedError("TODO: write horizon_minutes()")


def win_rate(outcomes: list) -> float:
    """Share of "win", "tie" and "loss" outcomes that the agent wins, a tie counting as half.
    Example: win_rate(["win", "tie", "loss", "loss"]) -> 0.375"""
    raise NotImplementedError("TODO: write win_rate()")
