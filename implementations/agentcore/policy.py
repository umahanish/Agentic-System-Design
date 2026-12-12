"""Policy engine: decides, before any tool runs, whether it may run.

The model never decides this. Each tool has a default approval level, and a
domain can add rules that look at the tool's input (for example, the refund
amount) and raise or lower the level.

Levels (see assets/hitl-levels.svg):
  L0  read only                    -> allow
  L1  low-risk write               -> allow, user is told
  L2  user must confirm            -> ask the user
  L3  staff member must approve    -> ask a staff approver
  L4  never the agent              -> deny; the agent may only draft
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

LEVELS = ("L0", "L1", "L2", "L3", "L4")


@dataclass
class Decision:
    action: str          # "allow", "approve" (needs a human) or "deny"
    level: str
    reason: str
    approver: str = ""   # "user" or "staff" when action == "approve"


def decision_for_level(level: str, reason: str = "") -> Decision:
    if level in ("L0", "L1"):
        return Decision("allow", level, reason or "low risk")
    if level == "L2":
        return Decision("approve", level, reason or "user must confirm", "user")
    if level == "L3":
        return Decision("approve", level, reason or "staff approval required", "staff")
    return Decision("deny", level, reason or "only a human may do this; the agent can draft it")


# A rule gets the tool input and the session, and returns a Decision or None (no opinion).
Rule = Callable[[dict[str, Any], Any], "Decision | None"]


class Policy:
    def __init__(self, rules: dict[str, list[Rule]] | None = None):
        self.rules = rules or {}

    def decide(self, tool_name: str, default_level: str, tool_input: dict[str, Any], session: Any) -> Decision:
        strongest: Decision | None = None
        for rule in self.rules.get(tool_name, []):
            d = rule(tool_input, session)
            if d is None:
                continue
            if d.action == "deny":
                return d  # a deny always wins
            if strongest is None or LEVELS.index(d.level) > LEVELS.index(strongest.level):
                strongest = d
        return strongest or decision_for_level(default_level)
