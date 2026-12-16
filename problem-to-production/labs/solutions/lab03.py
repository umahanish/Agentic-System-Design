"""Lab 3 (stage 3, design): size the system for millions of users.

"Millions of users" is not a design input. Requests per second at the busiest minute is. This lab
turns a customer count into peak load, then into concurrent requests (Little's law), tokens per
second, and the number of model replicas you need, with headroom and a whole zone allowed to fail.
"""

from __future__ import annotations

import math


def peak_rps(users: int, active_share: float, sessions_per_active_user: float, turns_per_session: float,
             peak_to_average: float) -> float:
    """Requests per second in the busiest period.

    Daily turns = users x active_share x sessions_per_active_user x turns_per_session.
    Average rps = daily turns / 86,400. Peak rps = average x peak_to_average."""
    daily = users * active_share * sessions_per_active_user * turns_per_session
    return daily / 86_400 * peak_to_average


def concurrency(rps: float, seconds_per_request: float) -> float:
    """Requests in flight at once, by Little's law: L = arrival rate x time in the system."""
    return rps * seconds_per_request


def output_tokens_per_second(rps: float, llm_calls_per_turn: float, output_tokens_per_call: float) -> float:
    """Generated tokens per second the model fleet must produce at peak."""
    return rps * llm_calls_per_turn * output_tokens_per_call


def replicas_needed(required: float, per_replica: float, headroom: float = 0.3) -> int:
    """Replicas so that each runs at most (1 - headroom) of what it can do. Round up. At least 1."""
    if per_replica <= 0:
        raise ValueError("per_replica must be positive")
    return max(1, math.ceil(required / (per_replica * (1 - headroom))))


def zone_safe_replicas(replicas: int, zones: int) -> int:
    """Replicas to spread over `zones` so that losing one whole zone still leaves `replicas` running.

    Put the same number in every zone: per_zone = ceil(replicas / (zones - 1)), total = per_zone x zones.
    With one zone there is nothing to fail over to: raise ValueError."""
    if zones < 2:
        raise ValueError("you need at least 2 zones to survive losing one")
    return math.ceil(replicas / (zones - 1)) * zones


def tokens_per_minute(rps: float, llm_calls_per_turn: float, tokens_per_call: float) -> float:
    """Tokens a minute (input plus output) your API provider must allow at peak; compare with your
    rate limit before launch, not after."""
    return rps * 60 * llm_calls_per_turn * tokens_per_call
