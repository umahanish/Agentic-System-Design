"""Lab 1 (steps 02 and 16): cost guard and teardown. Know what the setup costs before you build it,
get warned before the bill grows, and take it down in an order that works."""

import math


def monthly_cost(items: list) -> float:
    """Dollars a month for items of (name, dollars_per_hour, count, hours_per_month).
    Example: monthly_cost([("gpu node", 1.0, 2, 730)]) -> 1460.0"""
    return sum(rate * count * hours for _name, rate, count, hours in items)


def idle_gpu_cost(dollars_per_hour: float, gpus: int, idle_hours_per_day: float, days: int = 30) -> float:
    """What GPUs cost while nobody uses them, over `days` days.
    Example: idle_gpu_cost(1.0, 3, 16) -> 1440.0"""
    return dollars_per_hour * gpus * idle_hours_per_day * days


def budget_alerts(budget: float, percents: list) -> list:
    """The spend, in dollars, at which each alert fires.
    Example: budget_alerts(300, [50, 80, 100]) -> [150.0, 240.0, 300.0]"""
    return [budget * p / 100 for p in percents]


def alert_day(budget: float, daily_spend: float, percent: float) -> int:
    """The day of the month (1, 2, ...) on which spend first reaches percent of the budget.
    Example: alert_day(300, 40, 80) -> 6   (day 6 is the first day spend reaches $240)"""
    return max(1, math.ceil(budget * percent / 100 / daily_spend - 1e-9))


def teardown_order(depends_on: dict) -> list:
    """Order to delete resources so nothing is deleted while something still depends on it.

    depends_on maps each resource to the resources it needs, for example the cluster needs the network.
    Delete dependents first: repeatedly take every resource that nothing left depends on, in
    alphabetical order, until none are left.
    Example: teardown_order({"cluster": ["network"], "network": []}) -> ["cluster", "network"]"""
    left = {name: set(needs) for name, needs in depends_on.items()}
    for needs in depends_on.values():
        for need in needs:
            left.setdefault(need, set())
    order = []
    while left:
        needed = {need for needs in left.values() for need in needs}
        free = sorted(name for name in left if name not in needed)
        if not free:
            raise ValueError("dependency cycle: " + ", ".join(sorted(left)))
        order += free
        for name in free:
            del left[name]
    return order
