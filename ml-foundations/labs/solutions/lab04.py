"""Lab 4: Bayes' rule. Work out how often an alarm is right, and how many alarms a day you will get."""


def evidence(prior: float, p_b_given_a: float, p_b_given_not_a: float) -> float:
    """P(B) = P(B|A) P(A) + P(B|not A) (1 - P(A)).
    Example: evidence(0.1, 2/3, 1/9) -> 0.1667"""
    return p_b_given_a * prior + p_b_given_not_a * (1 - prior)


def posterior(prior: float, p_b_given_a: float, p_b_given_not_a: float) -> float:
    """P(A|B) = P(B|A) P(A) / P(B).
    Example: posterior(0.1, 2/3, 1/9) -> 0.4"""
    return p_b_given_a * prior / evidence(prior, p_b_given_a, p_b_given_not_a)


def alerts(volume: int, prior: float, recall: float, false_positive_rate: float) -> tuple:
    """(true_alerts, false_alerts) among `volume` items.
    Example: alerts(10000, 0.005, 0.95, 0.02) -> (47.5, 199.0)"""
    bad = volume * prior
    return recall * bad, false_positive_rate * (volume - bad)
