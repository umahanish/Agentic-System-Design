"""Bayes' rule: update a belief when evidence arrives. P(A|B) = P(B|A) P(A) / P(B)."""

from __future__ import annotations


def evidence(prior: float, p_b_given_a: float, p_b_given_not_a: float) -> float:
    """P(B) by the law of total probability: P(B|A)P(A) + P(B|not A)P(not A)."""
    return p_b_given_a * prior + p_b_given_not_a * (1 - prior)


def posterior(prior: float, p_b_given_a: float, p_b_given_not_a: float) -> float:
    """P(A|B) = P(B|A)P(A) / P(B)."""
    return p_b_given_a * prior / evidence(prior, p_b_given_a, p_b_given_not_a)


def expected_counts(prior: float, recall: float, false_positive_rate: float, volume: int) -> dict[str, float]:
    """The same numbers as people: true and false alarms out of `volume` items."""
    bad = prior * volume
    good = volume - bad
    return {"bad": bad, "good": good, "caught": recall * bad, "missed": (1 - recall) * bad,
            "false_alarms": false_positive_rate * good, "quiet_good": (1 - false_positive_rate) * good}
