"""Exercise for lab 2: k-nearest neighbours. Write a router that labels a point by a vote of its closest examples."""

import math
from collections import Counter


def euclidean(a: list, b: list) -> float:
    """Straight-line distance: sqrt(sum((a_i - b_i)^2)).
    Example: euclidean([0, 0], [3, 4]) -> 5.0"""
    raise NotImplementedError("TODO: write euclidean()")


def majority_vote(labels_nearest_first: list) -> str:
    """The most common label. On a tie, pick the tied label that appears first (its member is nearest).
    Example: majority_vote(["a", "b", "b"]) -> "b"; majority_vote(["a", "b"]) -> "a" """
    raise NotImplementedError("TODO: write majority_vote()")


def knn_predict(query: list, points: list, labels: list, k: int) -> str:
    """Label the query by a majority vote of its k nearest points (Euclidean distance).
    Example: knn_predict([0, 0], [[1, 0], [5, 5], [0, 2]], ["x", "y", "z"], 1) -> "x" """
    raise NotImplementedError("TODO: write knn_predict()")
