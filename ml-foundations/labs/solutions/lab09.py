"""Lab 9: gradient descent. Take one step downhill, then many, and spot a learning rate that is too big."""


def step(w: float, b: float, grad_w: float, grad_b: float, lr: float) -> tuple:
    """theta <- theta - lr * gradient. Return the new (w, b).
    Example: step(1.0, 1.0, 2.0, -4.0, 0.1) -> (0.8, 1.4)"""
    return w - lr * grad_w, b - lr * grad_b


def descend(xs: list, ys: list, lr: float, steps: int) -> tuple:
    """Start at w = b = 0 and take `steps` gradient steps on the MSE loss. Return the final (w, b).
    Use dJ/dw = (2/n) sum x_i (y_hat_i - y_i) and dJ/db = (2/n) sum (y_hat_i - y_i) from lab 8.
    Example: descend([0, 1, 2], [1, 3, 5], 0.1, 500) -> about (2.0, 1.0)"""
    w = b = 0.0
    n = len(xs)
    for _ in range(steps):
        errs = [w * x + b - y for x, y in zip(xs, ys)]
        grad_w = 2 / n * sum(x * e for x, e in zip(xs, errs))
        grad_b = 2 / n * sum(errs)
        w, b = step(w, b, grad_w, grad_b, lr)
    return w, b


def diverged(losses: list) -> bool:
    """True when the last loss is larger than the first: the steps are climbing out of the bowl.
    Example: diverged([5.0, 9.0, 30.0]) -> True"""
    return losses[-1] > losses[0]
