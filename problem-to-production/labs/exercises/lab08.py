"""Exercise for lab 8 (stage 8, production go-live): the canary decides, not the calendar.

A new version (a new prompt, model, tool or image) gets a small share of real traffic first. You
compare it with the version it replaces on the same signals, and you promote, wait or roll back by a
rule you wrote before the release, not by how the team feels on the day.
"""

from __future__ import annotations

TRAFFIC_STEPS = (1, 5, 25, 50, 100)  # percent of traffic on the canary


def next_step(current_percent: int) -> int:
    """The next value in TRAFFIC_STEPS after current_percent. At 100 stay at 100. If current_percent
    is not a step, return the first step above it."""
    raise NotImplementedError("TODO: write next_step()")


def canary_decision(baseline: dict, canary: dict, min_requests: int = 500, max_error_delta: float = 0.005,
                    max_p95_ratio: float = 1.2, max_eval_drop: float = 0.02,
                    max_cost_ratio: float = 1.15) -> str:
    """Compare two summaries, each {"requests", "error_rate", "p95_ms", "eval_score", "cost_per_task"}.

    Check in this order and return the first that applies:
    1. canary error_rate - baseline error_rate > max_error_delta   -> "rollback: errors"
    2. baseline eval_score - canary eval_score > max_eval_drop     -> "rollback: quality"
    3. canary requests < min_requests                              -> "wait"
    4. canary p95_ms > baseline p95_ms x max_p95_ratio             -> "rollback: latency"
    5. canary cost_per_task > baseline cost_per_task x max_cost_ratio -> "rollback: cost"
    6. otherwise                                                   -> "promote"

    Errors and quality roll back at once, even on little traffic: you don't need 500 customers to see
    a broken release. Latency and cost need enough traffic to be trusted."""
    raise NotImplementedError("TODO: write canary_decision()")


def eval_gate(scores: dict, thresholds: dict) -> list[str]:
    """Release gate on the offline eval suite. For each suite in `thresholds` (in its order) report
    "<suite> <score:g> < <threshold:g>" if the score is lower, or "<suite> missing" if there is no score.
    Safety suites usually have a threshold of 1.0: one failure blocks the release."""
    raise NotImplementedError("TODO: write eval_gate()")


def release_plan(eval_failures: list[str], decisions: list[str]) -> str:
    """Walk one release. If the eval gate failed, return "blocked: " + "; ".join(eval_failures).
    Otherwise start at the first step (1%) and for each canary decision in order: "promote" moves to next_step(),
    "wait" stays, anything starting "rollback" returns "rolled back at <percent>%: <reason>".
    After the last decision return "live at <percent>%"."""
    raise NotImplementedError("TODO: write release_plan()")
