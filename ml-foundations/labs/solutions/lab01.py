"""Lab 1: cosine similarity. Write the score that RAG retrieval and a semantic cache rank by."""

import math


def dot(a: list, b: list) -> float:
    """Sum of the products of matching elements.
    Example: dot([3, 4], [4, 3]) -> 24"""
    return sum(x * y for x, y in zip(a, b))


def norm(a: list) -> float:
    """Length of a vector: the square root of the sum of squares.
    Example: norm([3, 4]) -> 5.0"""
    return math.sqrt(sum(x * x for x in a))


def cosine(a: list, b: list) -> float:
    """cos(theta) = a . b / (|a| |b|). If either vector is all zeros, return 0.0 (it has no direction).
    Example: cosine([3, 4], [4, 3]) -> 0.96"""
    na, nb = norm(a), norm(b)
    if na <= 0.0 or nb <= 0.0:
        return 0.0
    return dot(a, b) / (na * nb)


def top_k(query: list, docs: dict, k: int) -> list:
    """The ids of the k documents most similar to the query, best first. docs maps id -> vector.
    Break a tie by id, alphabetically, so the answer is the same every run.
    Example: top_k([1, 0], {"a": [0, 1], "b": [2, 0], "c": [1, 1]}, 2) -> ["b", "c"]"""
    ranked = sorted(docs, key=lambda d: (-cosine(query, docs[d]), d))
    return ranked[:k]
