"""Logistic regression: squash a straight line z = w x + b into a probability with the sigmoid."""

from __future__ import annotations

import math
from typing import Sequence


def sigmoid(z: float) -> float:
    """1 / (1 + e^-z), written so a large |z| never overflows."""
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def log_loss(ys: Sequence[int], ps: Sequence[float], eps: float = 1e-12) -> float:
    """Average binary cross-entropy (natural log): -[y log p + (1 - y) log(1 - p)]."""
    total = 0.0
    for y, p in zip(ys, ps):
        p = min(max(p, eps), 1 - eps)
        total -= y * math.log(p) + (1 - y) * math.log(1 - p)
    return total / len(ys)


def train(xs: Sequence[float], ys: Sequence[int], lr: float = 0.1, steps: int = 3000) -> tuple[float, float]:
    """Fit w and b by gradient descent on the log loss. Its gradient is simply the error times the input."""
    w = b = 0.0
    n = len(xs)
    for _ in range(steps):
        errs = [sigmoid(w * x + b) - y for x, y in zip(xs, ys)]
        w -= lr * sum(e * x for e, x in zip(errs, xs)) / n
        b -= lr * sum(errs) / n
    return w, b


def confusion(ys: Sequence[int], ps: Sequence[float], threshold: float) -> dict[str, float]:
    """Counts and rates at one threshold: precision = right among flagged, recall = flagged among positives."""
    tp = sum(1 for y, p in zip(ys, ps) if p >= threshold and y == 1)
    fp = sum(1 for y, p in zip(ys, ps) if p >= threshold and y == 0)
    fn = sum(1 for y, p in zip(ys, ps) if p < threshold and y == 1)
    tn = len(ys) - tp - fp - fn
    precision = tp / (tp + fp) if tp + fp else 1.0
    recall = tp / (tp + fn) if tp + fn else 1.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": precision, "recall": recall}
