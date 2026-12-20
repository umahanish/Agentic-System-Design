"""Exercise for lab 5: logistic regression. Turn a score into a probability and the probability into a decision."""

import math


def sigmoid(z: float) -> float:
    """1 / (1 + e^-z). For negative z use e^z / (1 + e^z), so z = -1000 does not overflow.
    Example: sigmoid(0) -> 0.5"""
    raise NotImplementedError("TODO: write sigmoid()")


def predict_proba(x: float, w: float, b: float) -> float:
    """p = sigmoid(w x + b).
    Example: predict_proba(3, 1.1, -3.0) -> sigmoid(0.3) = 0.574"""
    raise NotImplementedError("TODO: write predict_proba()")


def decide(p: float, threshold: float) -> str:
    """Return "person" when p is at or above the threshold, else "agent".
    Example: decide(0.8, 0.8) -> "person" """
    raise NotImplementedError("TODO: write decide()")
