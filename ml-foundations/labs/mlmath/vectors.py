"""Vectors as plain Python lists: dot product, length, cosine similarity and Euclidean distance."""

from __future__ import annotations

import math
from typing import Sequence

Vector = Sequence[float]


def dot(a: Vector, b: Vector) -> float:
    """Sum of element-by-element products."""
    if len(a) != len(b):
        raise ValueError(f"vectors have different lengths: {len(a)} and {len(b)}")
    return sum(x * y for x, y in zip(a, b))


def norm(a: Vector) -> float:
    """Length of a vector: the square root of a . a."""
    return math.sqrt(dot(a, a))


def cosine(a: Vector, b: Vector) -> float:
    """cos(theta) = a . b / (|a| |b|). A zero vector has no direction, so it scores 0.0."""
    na, nb = norm(a), norm(b)
    if na <= 0.0 or nb <= 0.0:  # an all-zero vector has no direction
        return 0.0
    return dot(a, b) / (na * nb)


def angle_degrees(a: Vector, b: Vector) -> float:
    """The angle between two vectors, in degrees."""
    return math.degrees(math.acos(max(-1.0, min(1.0, cosine(a, b)))))


def euclidean(a: Vector, b: Vector) -> float:
    """Straight-line distance: sqrt(sum((a_i - b_i)^2))."""
    if len(a) != len(b):
        raise ValueError(f"vectors have different lengths: {len(a)} and {len(b)}")
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def add(a: Vector, b: Vector) -> list[float]:
    return [x + y for x, y in zip(a, b)]


def sub(a: Vector, b: Vector) -> list[float]:
    return [x - y for x, y in zip(a, b)]


def scale(a: Vector, k: float) -> list[float]:
    return [x * k for x in a]


def mean(vectors: Sequence[Vector]) -> list[float]:
    """The average vector (the centre of a cloud of points)."""
    n = len(vectors)
    return [sum(col) / n for col in zip(*vectors)]


def unit(a: Vector) -> list[float]:
    """The same direction, length 1."""
    n = norm(a)
    return [x / n for x in a] if n else [0.0 for _ in a]
