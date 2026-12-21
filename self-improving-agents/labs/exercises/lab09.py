"""Exercise for lab 9: a compute budget for a coding agent. Give each next attempt to the task where it helps most."""


def marginal_gain(p: float, k: int) -> float:
    """Extra chance of solving a task by making attempt k + 1: coverage(k + 1) - coverage(k) = p (1 - p)^k.
    Example: marginal_gain(0.5, 1) -> 0.25"""
    raise NotImplementedError("TODO: write marginal_gain()")


def allocate(ps: list, budget: int) -> list:
    """Give every task one attempt, then hand out the rest one at a time to the task with the largest
    marginal gain (ties: the lower index). Return attempts per task.
    Example: allocate([0.9, 0.3], 4) -> [1, 3]"""
    raise NotImplementedError("TODO: write allocate()")


def expected_solved(ps: list, ks: list) -> float:
    """Expected number of tasks with at least one right attempt.
    Example: expected_solved([0.5, 0.5], [1, 2]) -> 1.25"""
    raise NotImplementedError("TODO: write expected_solved()")
