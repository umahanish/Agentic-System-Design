"""Exercise for lab 1 (steps 02 and 16): cost guard and teardown. Know what the setup costs before you build it,
get warned before the bill grows, and take it down in an order that works."""

import math


def monthly_cost(items: list) -> float:
    """Dollars a month for items of (name, dollars_per_hour, count, hours_per_month).
    Example: monthly_cost([("gpu node", 1.0, 2, 730)]) -> 1460.0"""
    raise NotImplementedError("TODO: write monthly_cost()")


def idle_gpu_cost(dollars_per_hour: float, gpus: int, idle_hours_per_day: float, days: int = 30) -> float:
    """What GPUs cost while nobody uses them, over `days` days.
    Example: idle_gpu_cost(1.0, 3, 16) -> 1440.0"""
    raise NotImplementedError("TODO: write idle_gpu_cost()")


def budget_alerts(budget: float, percents: list) -> list:
    """The spend, in dollars, at which each alert fires.
    Example: budget_alerts(300, [50, 80, 100]) -> [150.0, 240.0, 300.0]"""
    raise NotImplementedError("TODO: write budget_alerts()")


def alert_day(budget: float, daily_spend: float, percent: float) -> int:
    """The day of the month (1, 2, ...) on which spend first reaches percent of the budget.
    Example: alert_day(300, 40, 80) -> 6   (day 6 is the first day spend reaches $240)"""
    raise NotImplementedError("TODO: write alert_day()")


def teardown_order(depends_on: dict) -> list:
    """Order to delete resources so nothing is deleted while something still depends on it.

    depends_on maps each resource to the resources it needs, for example the cluster needs the network.
    Delete dependents first: repeatedly take every resource that nothing left depends on, in
    alphabetical order, until none are left.
    Example: teardown_order({"cluster": ["network"], "network": []}) -> ["cluster", "network"]"""
    raise NotImplementedError("TODO: write teardown_order()")
