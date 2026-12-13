"""Latency and throughput metrics, computed the way serving benchmarks report them.

TTFT  time to first token: arrival -> first output token (queueing + prefill)
TPOT  time per output token after the first: (end - first token) / (output - 1)
ITL   inter-token latency: the gap between two consecutive tokens of one stream
E2E   end-to-end latency: arrival -> last token
Goodput: requests per second that met every SLO (not just finished)
"""

from __future__ import annotations


def percentile(values: list[float], p: float) -> float:
    """Linear-interpolation percentile, p in [0, 100]. Same as numpy's default method."""
    if not values:
        return 0.0
    xs = sorted(values)
    k = (len(xs) - 1) * p / 100.0
    lo = int(k)
    hi = min(lo + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def from_token_times(start: float, token_times: list[float]) -> dict:
    """Metrics for one streamed response, from the send time and the arrival time of each token."""
    if not token_times:
        raise ValueError("no tokens arrived")
    ttft = token_times[0] - start
    itl = [b - a for a, b in zip(token_times, token_times[1:])]
    e2e = token_times[-1] - start
    tpot = (token_times[-1] - token_times[0]) / (len(token_times) - 1) if len(token_times) > 1 else 0.0
    return {"ttft": ttft, "tpot": tpot, "e2e": e2e, "itl": itl, "tokens": len(token_times)}


def summarize(requests) -> dict:
    """p50/p90/p99 of TTFT, TPOT and E2E for finished simulator requests (seconds)."""
    out = {}
    for name in ("ttft", "tpot", "e2e"):
        vals = [getattr(r, name) for r in requests]
        for p in (50, 90, 99):
            out[f"{name}_p{p}"] = percentile(vals, p)
    return out


def goodput(requests, makespan: float, ttft_slo: float, tpot_slo: float) -> dict:
    ok = [r for r in requests if r.finish is not None and r.ttft <= ttft_slo and r.tpot <= tpot_slo]
    return {"met_slo": len(ok), "share": len(ok) / len(requests) if requests else 0.0,
            "goodput_rps": len(ok) / makespan if makespan else 0.0}
