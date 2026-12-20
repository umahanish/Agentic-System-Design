"""Exercise for lab 8: partial derivatives. Write the slopes of the MSE loss and check them numerically."""


def dj_dw(xs: list, ys: list, w: float, b: float) -> float:
    """dJ/dw = (2/n) sum x_i (w x_i + b - y_i).
    Example: dj_dw([1, 2], [2, 4], 1, 0) -> -5.0"""
    raise NotImplementedError("TODO: write dj_dw()")


def dj_db(xs: list, ys: list, w: float, b: float) -> float:
    """dJ/db = (2/n) sum (w x_i + b - y_i).
    Example: dj_db([1, 2], [2, 4], 1, 0) -> -3.0"""
    raise NotImplementedError("TODO: write dj_db()")


def numeric_derivative(f, x: float, h: float = 1e-5) -> float:
    """Central difference: (f(x + h) - f(x - h)) / (2 h).
    Example: numeric_derivative(lambda t: t * t, 3.0) -> about 6.0"""
    raise NotImplementedError("TODO: write numeric_derivative()")
