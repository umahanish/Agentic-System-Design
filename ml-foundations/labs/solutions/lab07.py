"""Lab 7: linear regression. Predict, score a line with MSE, and fit the best line exactly."""


def predict(x: float, w: float, b: float) -> float:
    """y_hat = w x + b.
    Example: predict(500, 0.012, 0.4) -> 6.4"""
    return w * x + b


def mse(xs: list, ys: list, w: float, b: float) -> float:
    """Mean squared error: (1/n) sum (y_hat_i - y_i)^2.
    Example: mse([1, 2], [2, 2], 1, 0) -> 0.5"""
    return sum((predict(x, w, b) - y) ** 2 for x, y in zip(xs, ys)) / len(xs)


def fit_line(xs: list, ys: list) -> tuple:
    """Least squares: w = sum((x - mx)(y - my)) / sum((x - mx)^2), b = my - w mx. Return (w, b).
    Example: fit_line([0, 1, 2], [1, 3, 5]) -> (2.0, 1.0)"""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    w = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return w, my - w * mx
