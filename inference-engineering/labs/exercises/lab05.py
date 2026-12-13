"""Exercise for lab 5: latency metrics. Compute what users feel from token timestamps."""

import math


def ttft(start: float, token_times: list[float]) -> float:
    """Time to first token: when the first token arrived minus when the request was sent."""
    raise NotImplementedError("TODO: write ttft()")


def tpot(token_times: list[float]) -> float:
    """Time per output token after the first: (last - first) / (number of tokens - 1).
    A single token has no gaps, so return 0.0."""
    raise NotImplementedError("TODO: write tpot()")


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile: sort the values and take the one at rank ceil(p/100 * n), counting from 1.
    p50 of [1, 2, 3, 4] -> 2 ; p99 of 100 values -> the 99th smallest."""
    raise NotImplementedError("TODO: write percentile()")


def meets_slo(ttft_s: float, tpot_s: float, ttft_slo_s: float, tpot_slo_s: float) -> bool:
    """True when a request met both targets. Goodput counts only these requests."""
    raise NotImplementedError("TODO: write meets_slo()")
