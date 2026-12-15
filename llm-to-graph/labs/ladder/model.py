"""A seeded mock model, a meter for tokens, cost and latency, and the price and speed assumptions.

The mock model does not read text. Each call has a kind ("classify", "agent_step", "judge" ...) and
the stage passes in how likely that call is to go wrong in that setting. A seeded random number
generator then decides. That keeps the lab fast, repeatable and honest about what it is: a model of
the tradeoffs, not a benchmark of a real model.
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field

# Claude Sonnet 5.5 list prices, USD per million tokens (the same figures as
# inference-engineering/labs/infer/costs.py, checked on the Claude pricing page on December 14, 2026).
PRICE_IN = 2.00
PRICE_OUT = 10.00

# Latency assumptions for one model call: a fixed overhead plus prefill and decode time.
CALL_OVERHEAD_S = 0.40
PREFILL_S_PER_TOKEN = 0.00003
DECODE_S_PER_TOKEN = 0.015
TOOL_S = 0.20            # one tool call (directory lookup, knowledge-base search)
HUMAN_MINUTES = 6.0      # an analyst's time to pick up one escalated ticket


@dataclass
class Event:
    step: int
    kind: str            # "model", "tool", "code" or "human"
    name: str
    in_tokens: int = 0
    out_tokens: int = 0
    seconds: float = 0.0
    chosen_by_model: bool = False   # did the model decide this step should happen?
    note: str = ""


@dataclass
class Meter:
    """Everything one ticket cost. Stages add events; the lab reads the totals."""
    events: list[Event] = field(default_factory=list)
    wall_seconds: float = 0.0   # elapsed time; parallel steps add only their slowest branch

    def model(self, name: str, in_tokens: int, out_tokens: int, chosen_by_model: bool = False,
              note: str = "", parallel_with_previous: bool = False) -> None:
        s = CALL_OVERHEAD_S + in_tokens * PREFILL_S_PER_TOKEN + out_tokens * DECODE_S_PER_TOKEN
        self._add(Event(len(self.events) + 1, "model", name, in_tokens, out_tokens, s, chosen_by_model, note),
                  parallel_with_previous)

    def tool(self, name: str, chosen_by_model: bool = False, note: str = "",
             parallel_with_previous: bool = False) -> None:
        self._add(Event(len(self.events) + 1, "tool", name, seconds=TOOL_S, chosen_by_model=chosen_by_model,
                        note=note), parallel_with_previous)

    def code(self, name: str, note: str = "") -> None:
        self._add(Event(len(self.events) + 1, "code", name, note=note), False)

    def human(self, name: str, note: str = "") -> None:
        self._add(Event(len(self.events) + 1, "human", name, note=note), False)

    def _add(self, ev: Event, parallel: bool) -> None:
        prev = self.events[-1] if self.events else None
        self.events.append(ev)
        if parallel and prev is not None:
            self.wall_seconds += max(0.0, ev.seconds - prev.seconds)
        else:
            self.wall_seconds += ev.seconds

    @property
    def model_calls(self) -> int:
        return sum(1 for e in self.events if e.kind == "model")

    @property
    def in_tokens(self) -> int:
        return sum(e.in_tokens for e in self.events)

    @property
    def out_tokens(self) -> int:
        return sum(e.out_tokens for e in self.events)

    @property
    def cost_usd(self) -> float:
        return (self.in_tokens * PRICE_IN + self.out_tokens * PRICE_OUT) / 1e6

    @property
    def model_chosen_steps(self) -> int:
        return sum(1 for e in self.events if e.chosen_by_model)

    def path(self) -> tuple[str, ...]:
        """The sequence of steps, used to measure whether the same ticket takes the same path every run."""
        return tuple(e.name for e in self.events)


class MockModel:
    """Decides, with a seeded coin, whether a model call goes wrong."""

    def __init__(self, seed: int | str):
        self.rng = random.Random(seed)

    def slips(self, error_rate: float) -> bool:
        """True if this call makes a mistake. error_rate is the chance of a mistake in this setting."""
        return self.rng.random() < error_rate

    def pick(self, options):
        return self.rng.choice(list(options))

    def extra_steps(self, most: int) -> int:
        """How many unplanned steps a free-running agent takes (searching again, re-reading a result)."""
        return self.rng.randint(0, most)
