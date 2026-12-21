"""Choosing one answer from many attempts: majority vote, or the answers that pass a check."""

from __future__ import annotations

import random
from collections import Counter

from .data import RIGHT
from .sampling import attempts


def majority_vote(answers: list[str]) -> str:
    """The most common answer; on a tie, the one that appeared first."""
    counts = Counter(answers)
    top = max(counts.values())
    return next(a for a in answers if counts[a] == top)


def check_passes(answer: str, verifier: dict, rng: random.Random) -> bool:
    """A noisy check: passes a right answer with chance tpr and a wrong one with chance fpr."""
    return rng.random() < (verifier["tpr"] if answer == RIGHT else verifier["fpr"])


def pick_with_check(answers: list[str], passed: list[bool]) -> str:
    """Vote among the answers that passed the check; if none passed, vote among all."""
    kept = [a for a, ok in zip(answers, passed) if ok]
    return majority_vote(kept or answers)


def selection_rates(task: dict, k: int, verifier: dict | None, trials: int = 400) -> dict:
    """Over many trials: how often some attempt is right (coverage), and how often each picker is right."""
    hit = vote = checked = 0
    for seed in range(trials):
        ans = attempts(task, k, seed)
        hit += RIGHT in ans
        vote += majority_vote(ans) == RIGHT
        if verifier is not None:
            rng = random.Random(f"check-{task['id']}-{seed}")
            checked += pick_with_check(ans, [check_passes(a, verifier, rng) for a in ans]) == RIGHT
    return {"coverage": hit / trials, "vote": vote / trials, "check": checked / trials}
