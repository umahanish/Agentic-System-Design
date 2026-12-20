"""Linear regression, its loss (MSE), the loss's partial derivatives and gradient descent."""

from __future__ import annotations

from typing import Callable, Sequence


def predict(x: float, w: float, b: float) -> float:
    """y-hat = w x + b."""
    return w * x + b


def mse(xs: Sequence[float], ys: Sequence[float], w: float, b: float) -> float:
    """J(w, b) = (1/n) sum (y-hat_i - y_i)^2."""
    return sum((predict(x, w, b) - y) ** 2 for x, y in zip(xs, ys)) / len(xs)


def fit_least_squares(xs: Sequence[float], ys: Sequence[float]) -> tuple[float, float]:
    """The exact best line: w = cov(x, y) / var(x), b = mean(y) - w mean(x)."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    w = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return w, my - w * mx


def gradients(xs: Sequence[float], ys: Sequence[float], w: float, b: float) -> tuple[float, float]:
    """dJ/dw = (2/n) sum x_i (y-hat_i - y_i) and dJ/db = (2/n) sum (y-hat_i - y_i)."""
    n = len(xs)
    errs = [predict(x, w, b) - y for x, y in zip(xs, ys)]
    return 2 / n * sum(x * e for x, e in zip(xs, errs)), 2 / n * sum(errs)


def numeric_derivative(f: Callable[[float], float], x: float, h: float = 1e-5) -> float:
    """Central difference (f(x + h) - f(x - h)) / 2h: a way to check any derivative you worked out by hand."""
    return (f(x + h) - f(x - h)) / (2 * h)


def gradient_descent(xs: Sequence[float], ys: Sequence[float], lr: float, steps: int,
                     w: float = 0.0, b: float = 0.0) -> list[tuple[float, float, float]]:
    """theta <- theta - lr * grad J(theta). Returns the path [(w, b, loss), ...], starting point included."""
    path = [(w, b, mse(xs, ys, w, b))]
    for _ in range(steps):
        gw, gb = gradients(xs, ys, w, b)
        w, b = w - lr * gw, b - lr * gb
        path.append((w, b, mse(xs, ys, w, b)))
    return path
