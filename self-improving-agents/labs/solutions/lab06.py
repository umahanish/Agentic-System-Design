"""Lab 6: self-improvement loops. Keep only checked work, select the best, and stop when it stalls."""


def keep_verified(examples: list) -> list:
    """examples: [(name, passed_check), ...]. Return the names whose check passed, in order.
    Example: keep_verified([("a", True), ("b", False)]) -> ["a"]"""
    return [name for name, ok in examples if ok]


def purity(kept: list, truly_right: set) -> float:
    """Share of the kept examples that are really right. 0.0 when nothing was kept.
    Example: purity(["a", "b", "c", "d"], {"a", "b", "c"}) -> 0.75"""
    if not kept:
        return 0.0
    return sum(k in truly_right for k in kept) / len(kept)


def select_top(scored: list, k: int) -> list:
    """scored: [(name, score), ...]. The k names with the highest score; ties by name.
    Example: select_top([("b", 2), ("a", 2), ("c", 5)], 2) -> ["c", "a"]"""
    return [name for name, _ in sorted(scored, key=lambda s: (-s[1], s[0]))[:k]]


def stalled(best_scores: list, patience: int) -> bool:
    """True when the best score has not risen in the last `patience` generations.
    Example: stalled([1.0, 2.0, 2.0, 2.0], 2) -> True"""
    if len(best_scores) <= patience:
        return False
    return max(best_scores[-patience:]) <= best_scores[-patience - 1]
