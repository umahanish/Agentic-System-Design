"""Exercise for lab 2: choosing the answer. Majority vote, and voting only among answers that pass a check."""

from collections import Counter


def majority_vote(answers: list) -> str:
    """The most common answer. On a tie, the tied answer that appeared first.
    Example: majority_vote(["b", "a", "a", "b", "c"]) -> "b" """
    raise NotImplementedError("TODO: write majority_vote()")


def pick_with_check(answers: list, passed: list) -> str:
    """Vote among the answers whose check passed. If none passed, vote among all of them.
    Example: pick_with_check(["x", "y", "x"], [False, True, False]) -> "y" """
    raise NotImplementedError("TODO: write pick_with_check()")


def selection_gap(coverage: float, picked_right: float) -> float:
    """The generation-verification gap: how often a right answer was there but not picked.
    Example: selection_gap(0.97, 0.45) -> 0.52"""
    raise NotImplementedError("TODO: write selection_gap()")
