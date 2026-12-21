"""Learning from feedback: run the tests, read the error, try again."""

from __future__ import annotations

import random


def success_after(p0: float, q: float, rounds: int) -> float:
    """Chance the task is fixed by the end of `rounds` repair rounds: 1 - (1 - p0)(1 - q)^rounds.
    p0 = first attempt right; q = one repair round fixes a failing attempt."""
    return 1 - (1 - p0) * (1 - q) ** rounds


def run_loop(p0: float, q: float, max_rounds: int, tests: dict, seed: int) -> list[dict]:
    """One simulated repair loop. Each round: the attempt is right or not; the tests pass or fail it.
    Stops when the tests pass or the rounds run out. Returns one row per attempt."""
    rng = random.Random(seed)
    rows, right = [], rng.random() < p0
    for r in range(max_rounds + 1):
        passed = rng.random() < (tests["tpr"] if right else tests["fpr"])
        rows.append({"round": r, "right": right, "tests_pass": passed})
        if passed:
            break
        right = right or rng.random() < q
    return rows


def loop_stats(p0: float, q: float, max_rounds: int, tests: dict, trials: int = 1000) -> dict:
    """Over many loops: shipped right, shipped wrong (tests fooled), gave up, and average attempts."""
    right = wrong = gave_up = calls = 0
    for seed in range(trials):
        rows = run_loop(p0, q, max_rounds, tests, seed)
        calls += len(rows)
        last = rows[-1]
        if not last["tests_pass"]:
            gave_up += 1
        elif last["right"]:
            right += 1
        else:
            wrong += 1
    return {"shipped_right": right / trials, "shipped_wrong": wrong / trials, "gave_up": gave_up / trials,
            "attempts": calls / trials}
