"""Exercise for lab 1: cosine similarity. Write the score that RAG retrieval and a semantic cache rank by."""

import math


def dot(a: list, b: list) -> float:
    """Sum of the products of matching elements.
    Example: dot([3, 4], [4, 3]) -> 24"""
    raise NotImplementedError("TODO: write dot()")


def norm(a: list) -> float:
    """Length of a vector: the square root of the sum of squares.
    Example: norm([3, 4]) -> 5.0"""
    raise NotImplementedError("TODO: write norm()")


def cosine(a: list, b: list) -> float:
    """cos(theta) = a . b / (|a| |b|). If either vector is all zeros, return 0.0 (it has no direction).
    Example: cosine([3, 4], [4, 3]) -> 0.96"""
    raise NotImplementedError("TODO: write cosine()")


def top_k(query: list, docs: dict, k: int) -> list:
    """The ids of the k documents most similar to the query, best first. docs maps id -> vector.
    Break a tie by id, alphabetically, so the answer is the same every run.
    Example: top_k([1, 0], {"a": [0, 1], "b": [2, 0], "c": [1, 1]}, 2) -> ["b", "c"]"""
    raise NotImplementedError("TODO: write top_k()")
