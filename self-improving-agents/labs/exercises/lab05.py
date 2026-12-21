"""Exercise for lab 5: planning as search. Greedy choice versus a beam that keeps several plans open."""


def greedy_path(tree: dict, root: str) -> list:
    """Follow the child with the highest estimate until a leaf. tree: {node: [(child, estimate), ...]}.
    Ties: the child listed first.
    Example: greedy_path({"s": [("a", 0.6), ("b", 0.4)], "a": [("c", 0.9)]}, "s") -> ["s", "a", "c"]"""
    raise NotImplementedError("TODO: write greedy_path()")


def beam_leaves(tree: dict, root: str, width: int) -> list:
    """Keep the `width` best partial paths at each depth (by the last estimate; ties by node name),
    and return every leaf reached, in the order reached.
    Example: beam_leaves({"s": [("a", 0.6), ("b", 0.4)]}, "s", 1) -> ["a"]"""
    raise NotImplementedError("TODO: write beam_leaves()")


def best_leaf(leaves: list, reward: dict) -> str:
    """The leaf with the highest checked reward (missing means 0). Ties: the first in the list.
    Example: best_leaf(["a", "b"], {"a": 0.2, "b": 0.7}) -> "b" """
    raise NotImplementedError("TODO: write best_leaf()")
