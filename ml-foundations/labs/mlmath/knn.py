"""k-nearest neighbours: label a new point by a vote of the k labelled points closest to it."""

from __future__ import annotations

from collections import Counter
from typing import Callable, Sequence

from .vectors import Vector, cosine, euclidean


def cosine_distance(a: Vector, b: Vector) -> float:
    """1 - cosine similarity: 0 for the same direction, 1 for unrelated, 2 for opposite."""
    return 1.0 - cosine(a, b)


def neighbours(query: Vector, points: Sequence[Vector], k: int,
               distance: Callable[[Vector, Vector], float] = euclidean) -> list[tuple[int, float]]:
    """The k closest points as (index, distance), nearest first. Ties keep the original order."""
    scored = [(i, distance(query, p)) for i, p in enumerate(points)]
    return sorted(scored, key=lambda pair: pair[1])[:k]


def vote(labels_nearest_first: Sequence[str]) -> str:
    """Majority vote. A tie goes to the tied label whose member is nearest (it appears first)."""
    counts = Counter(labels_nearest_first)
    best = max(counts.values())
    return next(label for label in labels_nearest_first if counts[label] == best)


def predict(query: Vector, points: Sequence[Vector], labels: Sequence[str], k: int = 3,
            distance: Callable[[Vector, Vector], float] = euclidean) -> tuple[str, list[tuple[int, float]]]:
    """The predicted label and the neighbours that voted for it."""
    near = neighbours(query, points, k, distance)
    return vote([labels[i] for i, _d in near]), near


def leave_one_out_accuracy(points: Sequence[Vector], labels: Sequence[str], k: int,
                           distance: Callable[[Vector, Vector], float] = euclidean) -> float:
    """Hide each point in turn, predict it from the rest, and count how often the vote is right."""
    right = 0
    for i, p in enumerate(points):
        rest = [q for j, q in enumerate(points) if j != i]
        rest_labels = [l for j, l in enumerate(labels) if j != i]
        guess, _ = predict(p, rest, rest_labels, k, distance)
        right += guess == labels[i]
    return right / len(points)
