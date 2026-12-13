"""Speculative decoding: a cheap drafter guesses k tokens, the big model checks them in one pass.

With acceptance rate alpha (the chance the target model agrees with each draft
token) and k drafted tokens, one verify pass yields on average

    E[tokens] = (1 - alpha^(k+1)) / (1 - alpha)

tokens (Leviathan, Kalman and Matias, 2023). If one draft token costs c of a
target decode step, the speedup over plain decoding is

    speedup = E[tokens] / (1 + k * c)

The output distribution is unchanged: rejected tokens are resampled from the
target model, so speculative decoding is a pure latency optimization.
"""

from __future__ import annotations

import random


def expected_tokens(alpha: float, k: int) -> float:
    if not 0 <= alpha <= 1:
        raise ValueError("alpha must be between 0 and 1")
    if alpha == 1:
        return k + 1
    return (1 - alpha ** (k + 1)) / (1 - alpha)


def speedup(alpha: float, k: int, draft_cost: float) -> float:
    return expected_tokens(alpha, k) / (1 + k * draft_cost)


def best_k(alpha: float, draft_cost: float, k_max: int = 12) -> tuple[int, float]:
    best = max(range(1, k_max + 1), key=lambda k: speedup(alpha, k, draft_cost))
    return best, speedup(alpha, best, draft_cost)


def simulate(alpha: float, k: int, n_tokens: int = 10_000, seed: int = 1) -> dict:
    """Monte Carlo check of the formula: draft k, accept while each token passes, then the
    target adds one token of its own (the correction, or a bonus token if all k passed)."""
    rng = random.Random(seed)
    produced, passes = 0, 0
    while produced < n_tokens:
        accepted = 0
        while accepted < k and rng.random() < alpha:
            accepted += 1
        produced += accepted + 1
        passes += 1
    return {"tokens_per_pass": produced / passes, "passes": passes}
