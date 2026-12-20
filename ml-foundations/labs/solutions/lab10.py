"""Lab 10: the routing policy. Combine the numbers from labs 1, 5 and 6 into one decision."""

import math


def route(probs: list, intents: list, p_person: float, article_score: float,
          max_bits: float = 1.0, escalate_at: float = 0.8, answer_at: float = 0.9) -> str:
    """Decide in this order:
    1. p_person >= escalate_at          -> "person"
    2. entropy(probs) > max_bits (bits) -> "person"
    3. article_score >= answer_at       -> "answer"
    4. otherwise                        -> the intent with the highest probability (first one on a tie)
    Example: route([0.9, 0.1], ["billing", "access"], 0.1, 0.5) -> "billing" """
    if p_person >= escalate_at:
        return "person"
    if 0.0 - sum(p * math.log2(p) for p in probs if p > 0) > max_bits:
        return "person"
    if article_score >= answer_at:
        return "answer"
    return intents[probs.index(max(probs))]
