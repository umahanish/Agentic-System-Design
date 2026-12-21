"""Spend a fixed number of attempts where they help most: compute-optimal allocation."""

from __future__ import annotations

import random

from .data import RIGHT
from .sampling import attempts, coverage
from .select import majority_vote


def marginal_gain(p: float, k: int) -> float:
    """Extra chance of solving the task from attempt k + 1."""
    return coverage(p, k + 1) - coverage(p, k)


def allocate(ps: list[float], budget: int, minimum: int = 1) -> list[int]:
    """Give every task `minimum` attempts, then give each next attempt to the task where it adds most."""
    ks = [minimum] * len(ps)
    for _ in range(budget - minimum * len(ps)):
        i = max(range(len(ps)), key=lambda j: (marginal_gain(ps[j], ks[j]), -j))
        ks[i] += 1
    return ks


def expected_solved(ps: list[float], ks: list[int]) -> float:
    return sum(coverage(p, k) for p, k in zip(ps, ks))


def _ship(answers: list[str], passed: list[bool], stop_on_pass: bool) -> tuple[str | None, int]:
    """What one task ships under a policy, and how many attempts it used."""
    if stop_on_pass:
        first = next((i for i, ok in enumerate(passed) if ok), None)
        return (None, len(answers)) if first is None else (answers[first], first + 1)
    kept = [a for a, ok in zip(answers, passed) if ok]
    return (majority_vote(kept) if kept else None), len(answers)


def run_policy(tasks: list[dict], ks: list[int], tests: dict, stop_on_pass: bool, trials: int = 300) -> dict:
    """Simulate a policy over many trials. Each task gets up to ks[i] attempts.
    stop_on_pass=False: make all attempts at once, then vote among those that pass the tests.
    stop_on_pass=True: attempt one at a time and ship the first attempt the tests pass.
    Returns averages per trial: tasks shipped right, shipped wrong, not shipped, attempts used."""
    tally = {"right": 0, "wrong": 0, "not_shipped": 0, "attempts": 0}
    for seed in range(trials):
        for task, k in zip(tasks, ks):
            answers = attempts(task, k, seed)
            rng = random.Random(f"tests-{task['id']}-{seed}")
            passed = [rng.random() < (tests["tpr"] if a == RIGHT else tests["fpr"]) for a in answers]
            shipped, used = _ship(answers, passed, stop_on_pass)
            tally["attempts"] += used
            if shipped is None:
                tally["not_shipped"] += 1
            else:
                tally["right" if shipped == RIGHT else "wrong"] += 1
    return {key: value / trials for key, value in tally.items()}
