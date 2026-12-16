"""Exercise for lab 6 (stage 6, preprod): read a load test the way an SRE does.

Averages hide the users who wait. You report percentiles, you count goodput (requests that were both
correct and fast enough), and you compare them with the SLO you wrote in stage 3. ../p2p/loadgen.py
sends real concurrent requests to the mock or vLLM server and hands its results to these functions.
"""

from __future__ import annotations

import math


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile: sort, take rank ceil(p/100 x n) counting from 1 (at least rank 1).
    Raise ValueError on an empty list."""
    raise NotImplementedError("TODO: write percentile()")


def summarise(results: list[dict], duration_s: float) -> dict:
    """Summary of a load test. Each result is {"ok": bool, "latency_ms": float, "ttft_ms": float}.

    Return {"requests", "rps", "error_rate", "p50_ms", "p95_ms", "p99_ms"}. rps is requests /
    duration_s. Percentiles use the latency of the ok requests only; if none is ok they are math.inf."""
    raise NotImplementedError("TODO: write summarise()")


def goodput(results: list[dict], ttft_slo_ms: float, latency_slo_ms: float) -> float:
    """Share of all requests (0 to 1) that were ok AND met both the time-to-first-token SLO and the
    total latency SLO. A fast error is not good. Return 0.0 for no results."""
    raise NotImplementedError("TODO: write goodput()")


def slo_breaches(summary: dict, slo: dict) -> list[str]:
    """Compare a summary with an SLO such as {"p95_ms": 2000, "p99_ms": 5000, "error_rate": 0.01}.
    Return "<key> <measured> > <limit>" for each key in slo where the measured value is higher, in
    the order of slo's keys. Format numbers with :g."""
    raise NotImplementedError("TODO: write slo_breaches()")


def max_rps_within_slo(steps: list[dict], slo: dict) -> float:
    """Steps from a step-load test, each a summary with its offered "rps". Return the highest rps whose
    summary has no SLO breach. Return 0.0 if every step breaches. This number, not the rps where the
    server falls over, is the capacity you plan with."""
    raise NotImplementedError("TODO: write max_rps_within_slo()")
