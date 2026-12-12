"""Human in the loop: approval requests.

An approval request carries a plain summary of what will happen, so the person
approving does not need to read the conversation. Three approver modes:

  console  ask in the terminal (good for class demos)
  approve  say yes to everything (good for scripted demos)
  deny     say no to everything (the safe default for servers and tests)

In production the request goes to a queue, a staff console or the user's app,
and the agent's workflow waits (see 02-component-lld.md, approval service).
"""

from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass
class ApprovalRequest:
    id: str
    tool: str
    tool_input: dict[str, Any]
    level: str
    approver: str
    reason: str
    summary: str
    created_at: float = field(default_factory=time.time)
    status: str = "pending"      # pending, approved, denied
    decided_by: str = ""


class ApprovalQueue:
    def __init__(self, mode: str = "deny", ask: Callable[[str], str] | None = None):
        if mode not in {"console", "approve", "deny"}:
            raise ValueError("mode must be console, approve or deny")
        self.mode = mode
        self.ask = ask or input
        self.history: list[ApprovalRequest] = []

    def request(self, tool: str, tool_input: dict[str, Any], level: str, approver: str, reason: str,
                summary: str) -> ApprovalRequest:
        req = ApprovalRequest(uuid.uuid4().hex[:8], tool, tool_input, level, approver, reason, summary)
        self.history.append(req)
        if self.mode == "approve":
            req.status, req.decided_by = "approved", f"auto-{approver}"
        elif self.mode == "deny":
            req.status, req.decided_by = "denied", f"auto-{approver}"
        else:
            who = "You (the user)" if approver == "user" else "Staff approver"
            print(f"\n--- Approval needed ({level}) ---")
            print(f"{who}, please review: {summary}")
            print(f"Why: {reason}")
            print(f"Details: {json.dumps(tool_input)}")
            answer = self.ask("Approve? [y/N] ").strip().lower()
            req.status = "approved" if answer in {"y", "yes"} else "denied"
            req.decided_by = "console-user" if approver == "user" else "console-staff"
        return req
