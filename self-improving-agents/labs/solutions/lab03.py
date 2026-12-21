"""Lab 3: weak verifiers. Combine several noisy checks in log-odds, and find the first bad step."""

import math


def weight(tpr: float, fpr: float, passed: bool) -> float:
    """How much one check's result moves the log-odds that an answer is right.
    Passed: log(tpr / fpr). Failed: log((1 - tpr) / (1 - fpr)).
    Example: weight(0.9, 0.05, True) -> 2.8904"""
    if passed:
        return math.log(tpr / fpr)
    return math.log((1 - tpr) / (1 - fpr))


def combine(prior: float, results: list) -> float:
    """P(right) after independent checks. results: [(tpr, fpr, passed), ...].
    Start at log(prior / (1 - prior)), add each weight, turn back into a probability.
    Example: combine(0.3, [(0.9, 0.05, True)]) -> 0.8852"""
    z = math.log(prior / (1 - prior)) + sum(weight(t, f, ok) for t, f, ok in results)
    return 1 / (1 + math.exp(-z))


def first_bad_step(scores: list, threshold: float) -> int:
    """Index (from 0) of the first step whose score is below the threshold, or -1 if none.
    Example: first_bad_step([0.9, 0.2, 0.1], 0.5) -> 1"""
    for i, s in enumerate(scores):
        if s < threshold:
            return i
    return -1
