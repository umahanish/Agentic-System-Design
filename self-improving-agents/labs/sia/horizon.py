"""Long-horizon tasks: why reliability compounds, the 50% time horizon, and pairwise grading."""

from __future__ import annotations

import math


def chain_success(p: float, n: int) -> float:
    """Chance that n steps in a row all succeed when each succeeds with chance p."""
    return p ** n


def max_steps(p: float, target: float) -> int:
    """Most steps a task can have and still finish with chance >= target."""
    if p >= 1:
        raise ValueError("a perfect step never fails: no limit")
    return math.floor(math.log(target) / math.log(p) + 1e-12)


def sigmoid(z: float) -> float:
    return 1 / (1 + math.exp(-z)) if z >= 0 else math.exp(z) / (1 + math.exp(z))


def fit_logistic(results: list[tuple[float, int]], lr: float = 0.5, steps: int = 4000) -> tuple[float, float]:
    """Fit P(success) = sigmoid(a x + b) with x = log2(minutes), by gradient descent on cross-entropy."""
    a = b = 0.0
    xs = [math.log2(m) for m, _ in results]
    ys = [y for _, y in results]
    n = len(xs)
    for _ in range(steps):
        ga = gb = 0.0
        for x, y in zip(xs, ys):
            e = sigmoid(a * x + b) - y
            ga += e * x
            gb += e
        a -= lr * ga / n
        b -= lr * gb / n
    return a, b


def horizon_minutes(a: float, b: float, level: float = 0.5) -> float:
    """Task length (minutes) at which the fitted success chance equals `level` (50% by default)."""
    return 2 ** ((math.log(level / (1 - level)) - b) / a)


def win_rate(outcomes: list[str]) -> float:
    """Share of comparisons the agent wins, counting a tie as half a win."""
    return (outcomes.count("win") + 0.5 * outcomes.count("tie")) / len(outcomes)
