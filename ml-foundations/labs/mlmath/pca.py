"""Principal component analysis with power iteration: find the direction a cloud of points spreads most."""

from __future__ import annotations

from typing import Sequence

from .vectors import Vector, dot, mean, norm, sub, unit


def center(points: Sequence[Vector]) -> tuple[list[list[float]], list[float]]:
    """Subtract the mean from every point. Returns (centred points, mean)."""
    mu = mean(points)
    return [sub(p, mu) for p in points], mu


def covariance(centred: Sequence[Vector]) -> list[list[float]]:
    """Covariance matrix C[i][j] = average of x_i * x_j over centred points (dividing by n - 1)."""
    n, d = len(centred), len(centred[0])
    return [[sum(p[i] * p[j] for p in centred) / (n - 1) for j in range(d)] for i in range(d)]


def mat_vec(m: Sequence[Vector], v: Vector) -> list[float]:
    return [dot(row, v) for row in m]


def power_iteration(m: Sequence[Vector], steps: int = 200) -> tuple[list[float], float]:
    """The top eigenvector of a symmetric matrix and its eigenvalue: multiply, normalise, repeat."""
    v = unit([1.0 + 0.1 * i for i in range(len(m))])  # any start that is not at right angles to the answer
    for _ in range(steps):
        w = mat_vec(m, v)
        if norm(w) <= 0.0:
            return v, 0.0
        v = unit(w)
    if max(v, key=abs) < 0:  # pick the sign that points mostly "up", so the answer is the same every run
        v = [-x for x in v]
    return v, dot(v, mat_vec(m, v))


def deflate(m: Sequence[Vector], v: Vector, value: float) -> list[list[float]]:
    """Remove a found component so power iteration finds the next one."""
    return [[m[i][j] - value * v[i] * v[j] for j in range(len(m))] for i in range(len(m))]


def components(points: Sequence[Vector], k: int) -> tuple[list[list[float]], list[float], list[float], float]:
    """The top k directions, their variances, the mean, and the total variance."""
    centred, mu = center(points)
    c = covariance(centred)
    total = sum(c[i][i] for i in range(len(c)))
    vecs, values = [], []
    for _ in range(k):
        v, value = power_iteration(c)
        vecs.append(v)
        values.append(value)
        c = deflate(c, v, value)
    return vecs, values, mu, total


def project(x: Vector, mu: Vector, v: Vector) -> float:
    """z = v^T (x - mu): where x lands on the line through the mean along v (|v| = 1)."""
    return dot(v, sub(x, mu))
