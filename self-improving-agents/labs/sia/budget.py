"""Spend a fixed number of attempts where they help most: compute-optimal allocation."""

from __future__ import annotations

from .sampling import coverage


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


def run_policy(tasks: list[dict], ks: list[int], tests: dict, stop_on_pass: bool, trials: int = 300) -> dict:
    """Simulate a policy over many trials. Each task gets up to ks[i] attempts.
    stop_on_pass=False: make all attempts at once, then vote among those that pass the tests.
    stop_on_pass=True: attempt one at a time and ship the first attempt the tests pass.
    Returns averages per trial: tasks shipped right, shipped wrong, not shipped, attempts used."""
    import random
    from .data import RIGHT
    from .sampling import attempts
    from .select import majority_vote
    right = wrong = none = used = 0
    for seed in range(trials):
        for task, k in zip(tasks, ks):
            ans = attempts(task, k, seed)
            rng = random.Random(f"tests-{task['id']}-{seed}")
            passed = [rng.random() < (tests["tpr"] if a == RIGHT else tests["fpr"]) for a in ans]
            if stop_on_pass:
                first = next((i for i, ok in enumerate(passed) if ok), None)
                used += k if first is None else first + 1
                shipped = None if first is None else ans[first]
            else:
                used += k
                kept = [a for a, ok in zip(ans, passed) if ok]
                shipped = majority_vote(kept) if kept else None
            if shipped is None:
                none += 1
            elif shipped == RIGHT:
                right += 1
            else:
                wrong += 1
    return {"right": right / trials, "wrong": wrong / trials, "not_shipped": none / trials,
            "attempts": used / trials}
