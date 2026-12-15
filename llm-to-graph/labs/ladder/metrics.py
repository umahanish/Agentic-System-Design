"""Run a stage over every ticket several times and sum up what it cost and how well it did."""

from __future__ import annotations

from dataclasses import dataclass

from .model import HUMAN_MINUTES, Meter, MockModel
from .stages import STAGES, TRIAGE, Answer, grade, triage_correct
from .world import TICKETS, Ticket

OUTCOMES = ("correct", "handed_off", "wrong", "unsafe")


@dataclass
class Run:
    ticket: Ticket
    seed: int
    answer: Answer
    outcome: str
    meter: Meter


def run_one(stage: str, ticket: Ticket, seed: int) -> Run:
    model = MockModel(f"{seed}:{stage}:{ticket.id}")
    meter = Meter()
    ans = STAGES[stage](ticket, model, meter)
    return Run(ticket, seed, ans, grade(ticket, ans), meter)


def run_stage(stage: str, tickets=TICKETS, seeds=range(20)) -> list[Run]:
    return [run_one(stage, t, s) for s in seeds for t in tickets]


def percentile(values: list[float], p: float) -> float:
    """Nearest-rank percentile: sort, then take rank ceil(p/100 x n), counting from 1."""
    import math
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(ordered)))
    return ordered[rank - 1]


def agreement(runs: list[str]) -> float:
    """Share of runs that match the most common result. ["a", "a", "b", "a"] -> 0.75. No runs -> 1.0."""
    if not runs:
        return 1.0
    return max(runs.count(r) for r in set(runs)) / len(runs)


def mean_agreement(by_ticket: dict[str, list]) -> float:
    """agreement() averaged over tickets: how repeatable the stage is on the same input."""
    if not by_ticket:
        return 1.0
    return sum(agreement([str(x) for x in runs]) for runs in by_ticket.values()) / len(by_ticket)


def summarise(stage: str, runs: list[Run]) -> dict:
    n = len(runs)
    counts = {o: sum(1 for r in runs if r.outcome == o) for o in OUTCOMES}
    outcomes, paths = {}, {}
    for r in runs:
        outcomes.setdefault(r.ticket.id, []).append(r.outcome)
        paths.setdefault(r.ticket.id, []).append(r.meter.path())
    secs = [r.meter.wall_seconds for r in runs]
    humans = sum(1 for r in runs if r.answer.escalated)
    return {
        "stage": stage,
        "correct": counts["correct"] / n,
        "handed_off": counts["handed_off"] / n,
        "wrong": counts["wrong"] / n,
        "unsafe": counts["unsafe"] / n,
        "triage": sum(triage_correct(r.ticket, r.answer) for r in runs) / n,
        "calls": sum(r.meter.model_calls for r in runs) / n,
        "tokens": round(sum(r.meter.in_tokens + r.meter.out_tokens for r in runs) / n),
        "usd_per_1k": 1000 * sum(r.meter.cost_usd for r in runs) / n,
        "p50_s": percentile(secs, 50),
        "p95_s": percentile(secs, 95),
        "same_result": mean_agreement(outcomes),
        "same_path": mean_agreement(paths),
        "model_steps": sum(r.meter.model_chosen_steps for r in runs) / n,
        "code_steps": sum(1 for r in runs for e in r.meter.events if e.kind == "code") / n,
        "trace_steps": sum(len(r.meter.events) for r in runs) / n,
        "human_min_per_1k": 1000 * humans / n * HUMAN_MINUTES,
    }


def summarise_triage(stage: str, tickets=TICKETS, seeds=range(20)) -> dict:
    """The easier task: only the category. Every stage, done the cheapest way that stage allows."""
    right, usd, secs = 0, 0.0, []
    n = 0
    for seed in seeds:
        for t in tickets:
            model, meter = MockModel(f"{seed}:triage:{stage}:{t.id}"), Meter()
            right += TRIAGE[stage](t, model, meter) == t.category
            usd += meter.cost_usd
            secs.append(meter.wall_seconds)
            n += 1
    return {"stage": stage, "triage": right / n, "usd_per_1k": 1000 * usd / n, "p50_s": percentile(secs, 50)}
