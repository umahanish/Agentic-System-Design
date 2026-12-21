"""Combining weak checks with log-odds (naive Bayes), and checking each step of a solution."""

from __future__ import annotations

import math
import random


def log_odds(p: float) -> float:
    return math.log(p / (1 - p))


def prob(z: float) -> float:
    """Back from log-odds to a probability (the sigmoid)."""
    return 1 / (1 + math.exp(-z)) if z >= 0 else math.exp(z) / (1 + math.exp(z))


def weight(tpr: float, fpr: float, passed: bool) -> float:
    """How much one check's result moves the log-odds that the answer is right."""
    return math.log(tpr / fpr) if passed else math.log((1 - tpr) / (1 - fpr))


def combine(prior: float, results: list[tuple[float, float, bool]]) -> float:
    """P(right | all results), assuming the checks are independent given the truth."""
    return prob(log_odds(prior) + sum(weight(tpr, fpr, ok) for tpr, fpr, ok in results))


def first_bad_step(scores: list[float], threshold: float) -> int:
    """Index of the first step scoring below the threshold, or -1 when every step is fine."""
    return next((i for i, s in enumerate(scores) if s < threshold), -1)


def simulate(verifiers: dict, prior: float, n: int = 2000, seed: int = 7) -> list[tuple[bool, dict]]:
    """n candidate answers: each is right with chance `prior`, then every check runs independently."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        right = rng.random() < prior
        out.append((right, {name: rng.random() < (v["tpr"] if right else v["fpr"]) for name, v in verifiers.items()}))
    return out


def precision_recall(decisions: list[tuple[bool, bool]]) -> tuple[float, float]:
    """decisions: (truly right, accepted). Precision = right among accepted; recall = accepted among right."""
    tp = sum(r and a for r, a in decisions)
    acc = sum(a for _, a in decisions)
    pos = sum(r for r, _ in decisions)
    return (tp / acc if acc else 0.0), (tp / pos if pos else 0.0)
