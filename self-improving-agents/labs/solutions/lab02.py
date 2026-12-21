"""Lab 2: choosing the answer. Majority vote, and voting only among answers that pass a check."""

from collections import Counter


def majority_vote(answers: list) -> str:
    """The most common answer. On a tie, the tied answer that appeared first.
    Example: majority_vote(["b", "a", "a", "b", "c"]) -> "b" """
    counts = Counter(answers)
    top = max(counts.values())
    for a in answers:
        if counts[a] == top:
            return a


def pick_with_check(answers: list, passed: list) -> str:
    """Vote among the answers whose check passed. If none passed, vote among all of them.
    Example: pick_with_check(["x", "y", "x"], [False, True, False]) -> "y" """
    kept = [a for a, ok in zip(answers, passed) if ok]
    return majority_vote(kept if kept else answers)


def selection_gap(coverage: float, picked_right: float) -> float:
    """The generation-verification gap: how often a right answer was there but not picked.
    Example: selection_gap(0.97, 0.45) -> 0.52"""
    return coverage - picked_right
