"""Token economics: what a token is worth, how many you need, what they cost, and what you earn.

Four questions, one per pillar:

- Utility:      what is one task worth to the user, and how much token spend can that value carry?
- Demand:       how many tokens a day, and how many per second at the peak?
- Supply:       what does each supply plan (API models, caching, Batch, your own GPUs) cost per task?
- Monetization: what does the product earn per user, and what margin is left after tokens?

The use cases and every value, price and usage figure in DEFAULTS are example inputs for
teaching. Replace them with your own numbers. Claude API prices come from costs.py.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import agent_load, costs

DAYS_PER_MONTH = 30
SECONDS_PER_DAY = 86_400


@dataclass
class UseCase:
    name: str
    task: agent_load.AgentTask
    value_per_success: float     # USD the user gets from one successful task (example input)
    success_rate: float          # share of tasks that succeed on the chosen model (from your evals)
    model: str                   # cheapest Claude model that passes your evals for this use case
    share: float = 0.0           # share of interactive tasks (ignored when per_day is set)
    per_day: int = 0             # fixed tasks a day (for scheduled jobs such as a nightly report)
    batchable: bool = False      # can wait up to 24 hours, so it can use the Batch API
    small_model_ok: bool = False  # an open 8B model passed your evals for this use case
    alt_model: str = ""          # the next model you evaluated for this use case
    alt_success: float = 0.0     # its success rate on the same evals


def single_call(prefix: int, user: int, output: int) -> agent_load.AgentTask:
    """A use case with one model call: a FAQ answer, a ticket classification, a report."""
    return agent_load.AgentTask(system_and_tools=prefix, user_task=user, turns=1, output_per_turn=output, tool_result=0)


def service_desk_use_cases() -> list[UseCase]:
    """An IT service desk assistant sold to customer companies. All values are example inputs."""
    return [
        UseCase("FAQ answer", single_call(2_000, 400, 250), value_per_success=2.00, success_rate=0.85,
                model="claude-haiku-5-5", share=0.45, small_model_ok=True,
                alt_model="claude-sonnet-5-5", alt_success=0.85),
        UseCase("Ticket triage", single_call(3_000, 600, 80), value_per_success=0.75, success_rate=0.95,
                model="claude-haiku-5-5", share=0.30, small_model_ok=True,
                alt_model="claude-sonnet-5-5", alt_success=0.95),
        UseCase("Troubleshooting agent", agent_load.AgentTask(), value_per_success=12.00, success_rate=0.60,
                model="claude-sonnet-5-5", share=0.25,
                alt_model="claude-haiku-5-5", alt_success=0.25),
        UseCase("Nightly report", single_call(2_000, 20_000, 1_500), value_per_success=25.00, success_rate=0.95,
                model="claude-sonnet-5-5", per_day=100, batchable=True,
                alt_model="claude-haiku-5-5", alt_success=0.70),
    ]


@dataclass
class Demand:
    users: int = 5_000                 # paying seats
    sessions_per_user: float = 2.0     # sessions per user per working day
    tasks_per_session: float = 3.0
    peak_to_average: float = 3.0       # busiest hour / average hour
    retry_rate: float = 0.05           # share of tasks run again after an error or a bad answer
    growth_per_month: float = 0.15     # user growth per month


@dataclass
class Pricing:
    seat_usd_per_month: float = 10.00
    target_margin: float = 0.70        # gross margin after token cost
    segments: list = field(default_factory=lambda: [
        # name, share of users, usage relative to the average user
        ("light", 0.50, 0.3), ("typical", 0.35, 1.0), ("heavy", 0.12, 2.5), ("power", 0.03, 8.0)])


# ---------------------------------------------------------------------------
# Pillar 1: utility
# ---------------------------------------------------------------------------

def tokens_per_task(uc: UseCase) -> dict:
    calls = agent_load.calls(uc.task)
    return {"input": sum(c["input"] for c in calls), "output": sum(c["output"] for c in calls),
            "calls": len(calls)}


def value_per_task(uc: UseCase) -> float:
    """Expected value of one task: only successful tasks are worth anything."""
    return uc.success_rate * uc.value_per_success


def net_value(uc: UseCase, model: str, success_rate: float) -> float:
    """Value minus token cost per task, for one model with the success rate your evals measured."""
    return success_rate * uc.value_per_success - cost_per_task(uc, model)


def value_per_mtok(uc: UseCase) -> float:
    """USD of value per million tokens processed: the most this use case could pay for its tokens."""
    tok = tokens_per_task(uc)
    return value_per_task(uc) / (tok["input"] + tok["output"]) * 1e6


# ---------------------------------------------------------------------------
# Pillar 3 helpers: cost per task on the API, in steady state
# ---------------------------------------------------------------------------

def cost_per_task(uc: UseCase, model: str | None = None, caching: bool = True, batch: bool = False) -> float:
    """USD for one task on the Claude API, in steady state.

    With caching, the shared system prompt and tools are already warm (other tasks keep them in the
    cache), so every call reads them. Within an agent task each call reads what earlier calls wrote,
    and writes its own new tail for the next call. The last call's new tail is plain input: nothing
    reads it again.
    """
    model = model or uc.model
    calls = agent_load.calls(uc.task)
    usd = 0.0
    for i, c in enumerate(calls):
        if not caching:
            usd += costs.api_cost(model, c["input"], c["output"], batch=batch)
            continue
        read = max(c["cached_prefix"], uc.task.system_and_tools)
        new = c["input"] - read
        last = i == len(calls) - 1
        usd += costs.api_cost(model, new if last else 0, c["output"], cache_read=read,
                              cache_write=0 if last else new, batch=batch)
    return usd


# ---------------------------------------------------------------------------
# Pillar 2: demand
# ---------------------------------------------------------------------------

def tasks_per_day(cases: list[UseCase], d: Demand) -> dict[str, float]:
    """Tasks a day per use case, retries included."""
    interactive = d.users * d.sessions_per_user * d.tasks_per_session
    out = {}
    for uc in cases:
        n = uc.per_day if uc.per_day else interactive * uc.share
        out[uc.name] = n * (1 + d.retry_rate)
    return out


def demand(cases: list[UseCase], d: Demand) -> dict:
    """Daily volume and peak velocity, in tokens."""
    per_day = tasks_per_day(cases, d)
    tin = tout = 0.0
    peak_in = peak_out = 0.0
    for uc in cases:
        tok = tokens_per_task(uc)
        n = per_day[uc.name]
        tin += n * tok["input"]
        tout += n * tok["output"]
        if not uc.batchable:            # scheduled batch work does not add to the live peak
            peak_in += n * tok["input"] / SECONDS_PER_DAY * d.peak_to_average
            peak_out += n * tok["output"] / SECONDS_PER_DAY * d.peak_to_average
    return {"tasks_per_day": sum(per_day.values()), "input_per_day": tin, "output_per_day": tout,
            "avg_tokens_per_s": (tin + tout) / SECONDS_PER_DAY,
            "peak_input_per_min": peak_in * 60, "peak_output_per_min": peak_out * 60,
            "peak_output_per_s": peak_out}


def forecast(cases: list[UseCase], d: Demand, months: int) -> list[dict]:
    """Month-by-month demand as the user base grows."""
    rows = []
    for m in range(months):
        users = round(d.users * (1 + d.growth_per_month) ** m)
        dm = demand(cases, Demand(users, d.sessions_per_user, d.tasks_per_session, d.peak_to_average,
                                  d.retry_rate, d.growth_per_month))
        rows.append({"month": m + 1, "users": users, **dm})
    return rows


# ---------------------------------------------------------------------------
# Pillar 3: supply plans
# ---------------------------------------------------------------------------

def plan_cost(cases: list[UseCase], d: Demand, plan: str) -> dict[str, float]:
    """USD a day per use case for one API supply plan.

    single:  every use case on Claude Sonnet 5.5, no caching
    cached:  every use case on Claude Sonnet 5.5, caching on
    routed:  each use case on its cheapest passing model, caching on
    batched: routed, plus the Batch API for work that can wait
    """
    per_day = tasks_per_day(cases, d)
    out = {}
    for uc in cases:
        if plan == "single":
            usd = cost_per_task(uc, "claude-sonnet-5-5", caching=False)
        elif plan == "cached":
            usd = cost_per_task(uc, "claude-sonnet-5-5")
        elif plan == "routed":
            usd = cost_per_task(uc)
        elif plan == "batched":
            usd = cost_per_task(uc, batch=uc.batchable)
        else:
            raise ValueError(f"unknown plan {plan!r}")
        out[uc.name] = usd * per_day[uc.name]
    return out


def self_hosted_fleet(peak_output_tps: float, avg_output_tps: float, replica_output_tps: float,
                      gpu_hour_usd: float, n_gpus: int = 1, headroom: float = 0.7, spare: int = 1) -> dict:
    """Replicas for the peak at `headroom` of measured throughput, plus `spare` for failover.
    Utilization is the share of the paid capacity that average traffic uses."""
    replicas = math.ceil(peak_output_tps / (replica_output_tps * headroom)) + spare if replica_output_tps else 0
    usd_per_day = replicas * n_gpus * gpu_hour_usd * 24
    utilization = avg_output_tps / (replicas * replica_output_tps) if replicas else 0.0
    return {"replicas": replicas, "usd_per_day": usd_per_day, "utilization": utilization}


# ---------------------------------------------------------------------------
# Pillar 4: monetization
# ---------------------------------------------------------------------------

def gross_margin(revenue: float, cost: float) -> float:
    return (revenue - cost) / revenue


def segments(cases: list[UseCase], d: Demand, p: Pricing, usd_per_day: dict[str, float]) -> list[dict]:
    """Token cost and margin per user segment under a flat seat price.

    usd_per_day is one supply plan's daily cost per use case (from plan_cost). Interactive cost is
    shared by usage: a user with twice the average usage costs twice as much. Scheduled jobs
    (per_day use cases) are shared equally, like a platform cost.
    """
    shared = sum(usd_per_day[uc.name] for uc in cases if uc.per_day) / d.users
    usage = sum(usd_per_day[uc.name] for uc in cases if not uc.per_day) / d.users
    mean_mult = sum(share * mult for _, share, mult in p.segments)
    rows = []
    for name, share, mult in p.segments:
        cost_month = (usage * mult / mean_mult + shared) * DAYS_PER_MONTH
        rows.append({"segment": name, "share_of_users": share, "usage_x_average": mult / mean_mult,
                     "token_cost_per_month": cost_month, "seat_price": p.seat_usd_per_month,
                     "margin": gross_margin(p.seat_usd_per_month, cost_month)})
    return rows


def cost_plus_price(cost: float, target_margin: float) -> float:
    """Lowest price that keeps the target gross margin."""
    return cost / (1 - target_margin)


def break_even_tasks(seat_price: float, cost_per_task: float) -> int:
    """Whole tasks a seat can use in a month before its token cost passes its price."""
    return math.floor(seat_price / cost_per_task)
