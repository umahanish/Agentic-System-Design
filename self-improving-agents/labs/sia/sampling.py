"""Repeated sampling: try k times and count how often at least one attempt is right (coverage)."""

from __future__ import annotations

import random

from .data import RIGHT


def coverage(p: float, k: int) -> float:
    """Chance that at least one of k independent attempts is right: 1 - (1 - p)^k."""
    return 1 - (1 - p) ** k


def samples_needed(p: float, target: float) -> int:
    """The smallest k with coverage(p, k) >= target. 0 when target <= 0.
    Raises ValueError when the target can never be reached (p is 0, or target is 1 or more with p below 1)."""
    if target <= 0:
        return 0
    if p <= 0 or (target >= 1 and p < 1):
        raise ValueError("this target is never reached")
    k = 1
    while coverage(p, k) < target:
        k += 1
    return k


def attempt(task: dict, rng: random.Random) -> str:
    """One simulated attempt: the right answer with chance p, else a wrong answer by its share."""
    if rng.random() < task["p"]:
        return RIGHT
    r, acc = rng.random(), 0.0
    for name, share in task["wrong"].items():
        acc += share
        if r < acc:
            return name
    return name


def attempts(task: dict, k: int, seed: int = 0) -> list[str]:
    """k simulated attempts at one task, the same on every laptop for the same seed."""
    rng = random.Random(f"{task['id']}-{seed}")
    return [attempt(task, rng) for _ in range(k)]


def empirical_coverage(task: dict, k: int, trials: int = 400) -> float:
    """Share of trials in which at least one of k attempts was right."""
    return sum(RIGHT in attempts(task, k, seed) for seed in range(trials)) / trials
