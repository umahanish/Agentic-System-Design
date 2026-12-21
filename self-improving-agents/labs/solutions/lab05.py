"""Lab 5: planning as search. Greedy choice versus a beam that keeps several plans open."""


def greedy_path(tree: dict, root: str) -> list:
    """Follow the child with the highest estimate until a leaf. tree: {node: [(child, estimate), ...]}.
    Ties: the child listed first.
    Example: greedy_path({"s": [("a", 0.6), ("b", 0.4)], "a": [("c", 0.9)]}, "s") -> ["s", "a", "c"]"""
    path = [root]
    while tree.get(path[-1]):
        best = tree[path[-1]][0]
        for child in tree[path[-1]][1:]:
            if child[1] > best[1]:
                best = child
        path.append(best[0])
    return path


def beam_leaves(tree: dict, root: str, width: int) -> list:
    """Keep the `width` best partial paths at each depth (by the last estimate; ties by node name),
    and return every leaf reached, in the order reached.
    Example: beam_leaves({"s": [("a", 0.6), ("b", 0.4)]}, "s", 1) -> ["a"]"""
    frontier, leaves = [(root, 1.0)], []
    while frontier:
        nxt = []
        for node, _ in frontier:
            kids = tree.get(node, [])
            if not kids:
                leaves.append(node)
            nxt.extend(kids)
        nxt.sort(key=lambda c: (-c[1], c[0]))
        frontier = nxt[:width]
    return leaves


def best_leaf(leaves: list, reward: dict) -> str:
    """The leaf with the highest checked reward (missing means 0). Ties: the first in the list.
    Example: best_leaf(["a", "b"], {"a": 0.2, "b": 0.7}) -> "b" """
    best = leaves[0]
    for leaf in leaves[1:]:
        if reward.get(leaf, 0.0) > reward.get(best, 0.0):
            best = leaf
    return best
