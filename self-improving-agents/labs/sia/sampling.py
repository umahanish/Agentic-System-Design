"""Repeated sampling: try k times and count how often at least one attempt is right (coverage)."""

from __future__ import annotations

import math
import random

from .data import RIGHT


def coverage(p: float, k: int) -> float:
    """Chance that at least one of k independent attempts is right: 1 - (1 - p)^k."""
    return 1 - (1 - p) ** k


def samples_needed(p: float, target: float) -> int:
    """The smallest k with coverage(p, k) >= target. 0 when target <= 0; raises if p is 0."""
    if target <= 0:
        return 0
    if p <= 0:
        raise ValueError("an attempt that is never right never reaches the target")
    if p >= 1:
        return 1
    k = math.ceil(math.log(1 - target) / math.log(1 - p) - 1e-12)
    return max(k, 1)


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
