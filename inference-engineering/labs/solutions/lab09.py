"""Lab 9: token economics. Value a task, forecast token demand, and check the margin a price leaves."""

import math


def value_per_task(success_rate: float, value_per_success: float) -> float:
    """Expected value of one task in USD. Only a successful task is worth anything to the user.
    success_rate 0.6, value_per_success 12.0 -> 7.2"""
    return success_rate * value_per_success


def value_per_mtok(value_per_task: float, tokens_per_task: int) -> float:
    """USD of value per million tokens: the most a use case could pay for one million tokens
    and still break even for the user. Count input and output tokens together.
    value_per_task 7.2, tokens_per_task 93,000 -> about 77.4"""
    return value_per_task / tokens_per_task * 1e6


def daily_tokens(users: int, sessions_per_user: float, tasks_per_session: float, tokens_per_task: int) -> float:
    """Token demand per day: users x sessions per user x tasks per session x tokens per task."""
    return users * sessions_per_user * tasks_per_session * tokens_per_task


def peak_tokens_per_s(tokens_per_day: float, peak_to_average: float) -> float:
    """Tokens per second in the busiest hour: the daily average per second times the peak-to-average ratio.
    A day has 86,400 seconds."""
    return tokens_per_day / 86_400 * peak_to_average


def gross_margin(revenue: float, cost: float) -> float:
    """Share of revenue left after cost: (revenue - cost) / revenue. Negative when cost is above revenue.
    revenue is always above zero here."""
    return (revenue - cost) / revenue


def max_cost_per_task(price_per_task: float, target_margin: float) -> float:
    """Most a task may cost in tokens and still keep the target gross margin at this price."""
    return price_per_task * (1 - target_margin)


def break_even_tasks(seat_price: float, cost_per_task: float) -> int:
    """Whole tasks a seat can use in a month before its token cost passes its price. Round down:
    the task that would go past the price is already a loss. cost_per_task is always above zero."""
    return math.floor(seat_price / cost_per_task)
