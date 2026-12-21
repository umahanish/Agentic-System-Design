"""Exercise for lab 4: learning from feedback. Run the tests, read the error, repair, and know when to stop."""


def success_after(p0: float, q: float, rounds: int) -> float:
    """Chance the task is fixed after `rounds` repair rounds: 1 - (1 - p0) * (1 - q) ** rounds.
    Example: success_after(0.25, 0.35, 2) -> 0.6831"""
    raise NotImplementedError("TODO: write success_after()")


def rounds_needed(p0: float, q: float, target: float, max_rounds: int) -> int:
    """Fewest repair rounds (0 or more) that reach the target, or -1 if max_rounds is not enough.
    Example: rounds_needed(0.25, 0.35, 0.9, 10) -> 5"""
    raise NotImplementedError("TODO: write rounds_needed()")


def loop_outcome(test_results: list, max_rounds: int) -> tuple:
    """test_results[i] is True if the tests pass on attempt i (attempt 0, then repair rounds).
    Stop at the first pass, or after attempt max_rounds. Return (attempts_used, shipped).
    Example: loop_outcome([False, False, True], 5) -> (3, True)"""
    raise NotImplementedError("TODO: write loop_outcome()")
