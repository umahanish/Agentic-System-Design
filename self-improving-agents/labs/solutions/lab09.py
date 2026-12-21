"""Lab 9: a compute budget for a coding agent. Give each next attempt to the task where it helps most."""


def marginal_gain(p: float, k: int) -> float:
    """Extra chance of solving a task by making attempt k + 1: coverage(k + 1) - coverage(k) = p (1 - p)^k.
    Example: marginal_gain(0.5, 1) -> 0.25"""
    return p * (1 - p) ** k


def allocate(ps: list, budget: int) -> list:
    """Give every task one attempt, then hand out the rest one at a time to the task with the largest
    marginal gain (ties: the lower index). Return attempts per task.
    Example: allocate([0.9, 0.3], 4) -> [1, 3]"""
    ks = [1] * len(ps)
    for _ in range(budget - len(ps)):
        best = 0
        for i in range(1, len(ps)):
            if marginal_gain(ps[i], ks[i]) > marginal_gain(ps[best], ks[best]):
                best = i
        ks[best] += 1
    return ks


def expected_solved(ps: list, ks: list) -> float:
    """Expected number of tasks with at least one right attempt.
    Example: expected_solved([0.5, 0.5], [1, 2]) -> 1.25"""
    return sum(1 - (1 - p) ** k for p, k in zip(ps, ks))
