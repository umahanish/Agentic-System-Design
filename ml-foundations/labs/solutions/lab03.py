"""Lab 3: PCA. Centre the data, project a point onto a component, and choose how many components to keep."""


def center(points: list) -> tuple:
    """Subtract the mean from every point. Return (centred_points, mean), both as lists.
    Example: center([[1, 2], [3, 6]]) -> ([[-1.0, -2.0], [1.0, 2.0]], [2.0, 4.0])"""
    n = len(points)
    mean = [sum(col) / n for col in zip(*points)]
    return [[x - m for x, m in zip(p, mean)] for p in points], mean


def project(x: list, mean: list, v: list) -> float:
    """z = v^T (x - mean): the point's position along the unit direction v.
    Example: project([3, 4], [1, 1], [0.6, 0.8]) -> 3.6"""
    return sum(vi * (xi - mi) for xi, mi, vi in zip(x, mean, v))


def components_needed(variances: list, target: float) -> int:
    """How many components (largest first) keep at least `target` of the total variance.
    Example: components_needed([6, 3, 1], 0.9) -> 2   (6 + 3 = 9 of 10)"""
    total = sum(variances)
    kept = 0.0
    for i, value in enumerate(sorted(variances, reverse=True), 1):
        kept += value
        if kept / total >= target - 1e-12:
            return i
    return len(variances)
