"""Planning as search over a tree of next steps: greedy, beam and best-first."""

from __future__ import annotations

import heapq


def children(tree: dict, node: str) -> list[tuple[str, float]]:
    return tree.get(node, [])


def greedy(tree: dict, root: str) -> tuple[list[str], int]:
    """Always take the child the value model likes best. Returns (path, nodes looked at)."""
    path, node, seen = [root], root, 0
    while children(tree, node):
        kids = children(tree, node)
        seen += len(kids)
        node = max(kids, key=lambda c: c[1])[0]
        path.append(node)
    return path, seen


def beam(tree: dict, root: str, width: int, reward: dict) -> tuple[list[str], int]:
    """Keep the `width` best partial plans at each depth (by the value model), then choose the leaf
    with the best checked reward. Returns (path, nodes looked at)."""
    frontier, leaves, seen = [([root], 1.0)], [], 0
    while frontier:
        nxt = []
        for path, _ in frontier:
            kids = children(tree, path[-1])
            if not kids:
                leaves.append(path)
                continue
            seen += len(kids)
            nxt.extend((path + [c], est) for c, est in kids)
        nxt.sort(key=lambda pe: (-pe[1], pe[0][-1]))
        frontier = nxt[:width]
    best = max(leaves, key=lambda p: (reward.get(p[-1], 0.0), [-ord(ch) for ch in p[-1]]))
    return best, seen


def best_first(tree: dict, root: str, budget: int, reward: dict) -> tuple[list[str], int]:
    """Expand the most promising open node anywhere in the tree until `budget` nodes are looked at,
    then return the leaf with the best checked reward."""
    heap, leaves, seen = [(-1.0, [root])], [], 0
    while heap and seen < budget:
        _, path = heapq.heappop(heap)
        kids = children(tree, path[-1])
        if not kids:
            leaves.append(path)
            continue
        for c, est in kids:
            if seen >= budget:
                break
            seen += 1
            heapq.heappush(heap, (-est, path + [c]))
    leaves += [p for _, p in heap if not children(tree, p[-1])]
    if not leaves:
        return [root], seen
    return max(leaves, key=lambda p: reward.get(p[-1], 0.0)), seen
