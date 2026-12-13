"""Lab 5: latency metrics. Compute what users feel from token timestamps."""

import math


def ttft(start: float, token_times: list[float]) -> float:
    """Time to first token: when the first token arrived minus when the request was sent."""
    return token_times[0] - start


def tpot(token_times: list[float]) -> float:
    """Time per output token after the first: (last - first) / (number of tokens - 1).
    A single token has no gaps, so return 0.0."""
    if len(token_times) < 2:
        return 0.0
    return (token_times[-1] - token_times[0]) / (len(token_times) - 1)


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile: sort the values and take the one at rank ceil(p/100 * n), counting from 1.
    p50 of [1, 2, 3, 4] -> 2 ; p99 of 100 values -> the 99th smallest."""
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return ordered[rank - 1]


def meets_slo(ttft_s: float, tpot_s: float, ttft_slo_s: float, tpot_slo_s: float) -> bool:
    """True when a request met both targets. Goodput counts only these requests."""
    return ttft_s <= ttft_slo_s and tpot_s <= tpot_slo_s
