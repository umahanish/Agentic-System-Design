"""Exercise for lab 7 (stage 7, production readiness): error budgets, burn-rate alerts and failure drills.

An SLO of 99.9% gives you a budget of 0.1% bad requests. Alerts should fire when you are spending
that budget too fast, not on every error. The multiwindow, multi-burn-rate rules here follow the
Google SRE Workbook, chapter "Alerting on SLOs". The drill functions answer "what does the agent do
when the model provider is down or rate-limits us?" before it happens at 2 a.m.
"""

from __future__ import annotations

# (long window, short window, burn rate threshold, action), from the SRE Workbook table for a 99.9% SLO.
ALERT_RULES = (
    ("1h", "5m", 14.4, "page"),
    ("6h", "30m", 6.0, "page"),
    ("3d", "6h", 1.0, "ticket"),
)


def error_budget(slo: float, requests: int) -> int:
    """Bad requests you may have in the window: (1 - slo) x requests, rounded down."""
    raise NotImplementedError("TODO: write error_budget()")


def burn_rate(bad: int, total: int, slo: float) -> float:
    """How fast the budget is being spent: observed error ratio / (1 - slo). 1.0 spends exactly the
    budget over the SLO period. Return 0.0 when total is 0."""
    raise NotImplementedError("TODO: write burn_rate()")


def alert(rates: dict) -> str:
    """`rates` maps a window name ("5m", "30m", "1h", "6h", "3d") to its burn rate. Walk ALERT_RULES
    in order and return the action of the first rule whose long AND short window rates are both at or
    above its threshold (both are needed: the long window proves it matters, the short window proves
    it is still happening). Return "none" if no rule fires. A missing window counts as 0."""
    raise NotImplementedError("TODO: write alert()")


def backoff_delays(attempts: int, base_s: float, cap_s: float) -> list[float]:
    """Waits before each retry: base_s x 2**i for i = 0 .. attempts-1, never more than cap_s.
    In production add jitter (a random share of each wait) so clients don't retry in step."""
    raise NotImplementedError("TODO: write backoff_delays()")


def pick_provider(order: list[str], healthy: dict) -> str:
    """The first provider in `order` whose healthy[name] is True. If none is healthy return
    "degraded": the agent then answers from deterministic tools only and offers a human."""
    raise NotImplementedError("TODO: write pick_provider()")


def readiness(items: list[dict]) -> tuple[bool, list[str]]:
    """A launch checklist: each item is {"name", "done": bool, "blocker": bool}.
    Return (ready, open_blockers): ready is True only when every blocker is done; open_blockers lists
    the names of blockers not done, in checklist order. Items that are not blockers never stop a launch."""
    raise NotImplementedError("TODO: write readiness()")
