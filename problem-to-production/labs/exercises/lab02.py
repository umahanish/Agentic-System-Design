"""Exercise for lab 2 (stage 2, planning): the business case in tokens.

Before anyone builds, someone asks "what will this cost a month, and is it worth it?". You answer with
tokenomics: tokens per call, calls per task, tasks per month, and the price of each token. Then you
compare that with the value the task creates and with running an open-weight model yourself.

Prices below are list prices in USD per million tokens from the Claude pricing page, checked on
2026-12-16 (see ../../sources.md). Prices change: re-check them before you quote a number to a client.
"""

from __future__ import annotations

import math

# model -> (input, 5-minute cache write, cache read, output), USD per million tokens.
# Claude Haiku 5.5 is shown at its price for prompts up to 100K tokens.
PRICES = {
    "claude-fable-5-2": (8.00, 10.00, 0.20, 40.00),
    "claude-opus-5-5": (4.00, 5.00, 0.20, 20.00),
    "claude-sonnet-5-5": (2.00, 2.50, 0.10, 10.00),
    "claude-haiku-5-5": (0.10, 0.125, 0.01, 0.50),
}
BATCH_DISCOUNT = 0.5  # the Batch API charges half the list price, for work that can wait


def call_cost(input_tokens: int, output_tokens: int, model: str, cached_tokens: int = 0,
              cache_write_tokens: int = 0) -> float:
    """USD for one model call. `input_tokens` is the whole prompt; `cached_tokens` of it were read
    from the cache and `cache_write_tokens` of it were written to the cache. The rest is billed at
    the normal input price. Raise ValueError if cached + written is more than the prompt."""
    raise NotImplementedError("TODO: write call_cost()")


def monthly_cost(cost_per_task: float, tasks_per_day: float, days: int = 30) -> float:
    """USD a month: cost per task x tasks a day x days."""
    raise NotImplementedError("TODO: write monthly_cost()")


def self_hosted_cost_per_mtok(gpu_hour_usd: float, tokens_per_second: float, utilisation: float) -> float:
    """USD per million generated tokens on a GPU you rent by the hour.

    A GPU that could make `tokens_per_second` only does useful work `utilisation` of the time
    (0 to 1), but you pay for every hour. Return gpu_hour_usd divided by the million tokens it
    really makes in an hour. Return math.inf if utilisation or tokens_per_second is 0."""
    raise NotImplementedError("TODO: write self_hosted_cost_per_mtok()")


def break_even_mtok_per_month(fixed_monthly_usd: float, api_usd_per_mtok: float,
                              self_hosted_usd_per_mtok: float = 0.0) -> float:
    """Million tokens a month above which self-hosting is cheaper than the API.

    Self-hosting costs fixed_monthly_usd (GPUs you keep running, people to run them) plus
    self_hosted_usd_per_mtok; the API costs api_usd_per_mtok and nothing fixed. Return math.inf if
    the API is not dearer per token, because then self-hosting never wins on cost alone."""
    raise NotImplementedError("TODO: write break_even_mtok_per_month()")


def net_value_per_month(tasks_per_month: float, value_per_task: float, cost_per_task: float,
                        escalation_rate: float, human_cost_per_escalation: float) -> float:
    """What the agent is worth a month after its own costs.

    Value is created only by tasks the agent finishes (1 - escalation_rate of them). Every task costs
    cost_per_task in tokens; every escalated task also costs a person's time."""
    raise NotImplementedError("TODO: write net_value_per_month()")
