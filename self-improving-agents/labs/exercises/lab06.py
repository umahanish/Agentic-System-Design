"""Exercise for lab 6: self-improvement loops. Keep only checked work, select the best, and stop when it stalls."""


def keep_verified(examples: list) -> list:
    """examples: [(name, passed_check), ...]. Return the names whose check passed, in order.
    Example: keep_verified([("a", True), ("b", False)]) -> ["a"]"""
    raise NotImplementedError("TODO: write keep_verified()")


def purity(kept: list, truly_right: set) -> float:
    """Share of the kept examples that are really right. 0.0 when nothing was kept.
    Example: purity(["a", "b", "c", "d"], {"a", "b", "c"}) -> 0.75"""
    raise NotImplementedError("TODO: write purity()")


def select_top(scored: list, k: int) -> list:
    """scored: [(name, score), ...]. The k names with the highest score; ties by name.
    Example: select_top([("b", 2), ("a", 2), ("c", 5)], 2) -> ["c", "a"]"""
    raise NotImplementedError("TODO: write select_top()")


def stalled(best_scores: list, patience: int) -> bool:
    """True when the best score has not risen in the last `patience` generations.
    Example: stalled([1.0, 2.0, 2.0, 2.0], 2) -> True"""
    raise NotImplementedError("TODO: write stalled()")
