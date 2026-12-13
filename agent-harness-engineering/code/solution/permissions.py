"""Lab 3: the permission gate.

Every tool call passes through one function, check(), before it runs. The order
of the checks mirrors the Claude Agent SDK (checked December 13, 2026):

    1. hooks          (Lab 4; the harness runs them before calling check())
    2. deny rules     always win, even in bypassPermissions mode
    3. ask rules      always go to the approver, even in bypassPermissions mode
    4. permission mode
    5. allow rules
    6. the approver callback (the SDK calls it canUseTool); no callback = deny

Rules look like the SDK's:  "edit_file"  matches every edit_file call;
"run_command(rm *)" matches run_command calls whose command matches "rm *";
"read_file(secrets/*)" matches reads of anything under secrets/.

Modes (same names as the SDK):
    default            read-only tools run; anything else needs an allow rule or the approver
    acceptEdits        like default, and edit_file runs without asking
    plan               read-only tools only; nothing that changes anything
    dontAsk            only read-only tools and allow rules; never asks, denies the rest
    bypassPermissions  everything runs except deny and ask rules. Use only in a throwaway sandbox.

One harness-specific choice: read-only tools are pre-approved in every mode.
"""

from __future__ import annotations

from fnmatch import fnmatchcase
from typing import Callable

from basics import Decision

MODES = ("default", "acceptEdits", "plan", "dontAsk", "bypassPermissions")
EDIT_TOOLS = {"edit_file"}


def primary_arg(tool_input: dict) -> str:
    for key in ("command", "path", "prompt"):
        if key in tool_input:
            return str(tool_input[key])
    return ""


def rule_matches(rule: str, tool_name: str, tool_input: dict) -> bool:
    """Does a rule like "run_command(rm *)" match this call?"""
    # >>> LAB 3: Split the rule into tool name and optional (pattern); match the pattern with fnmatchcase.
    # | Hint: "edit_file" -> name only. "run_command(rm *)" -> name "run_command", pattern "rm *".
    # |       Match the pattern against primary_arg(tool_input).
    if "(" in rule and rule.endswith(")"):
        name, pattern = rule[:-1].split("(", 1)
    else:
        name, pattern = rule, None
    if name != tool_name:
        return False
    return pattern is None or fnmatchcase(primary_arg(tool_input), pattern)
    # <<< LAB 3


class PermissionPolicy:
    def __init__(self, mode: str = "default", allow=(), deny=(), ask=(),
                 can_use_tool: Callable[[str, dict, str], bool] | None = None):
        if mode not in MODES:
            raise ValueError(f"unknown mode {mode!r}, use one of {MODES}")
        self.mode = mode
        self.allow, self.deny, self.ask = list(allow), list(deny), list(ask)
        self.can_use_tool = can_use_tool  # can_use_tool(tool_name, tool_input, reason) -> bool

    def _approve(self, tool_name, tool_input, reason, source) -> Decision:
        if self.can_use_tool is None:
            return Decision("deny", f"{reason}, and no one is available to approve it", "no_approver")
        if self.can_use_tool(tool_name, tool_input, reason):
            return Decision("allow", f"approved: {reason}", source)
        return Decision("deny", f"the approver said no: {reason}", source)

    def check(self, tool_name: str, tool_input: dict, read_only: bool = False) -> Decision:
        """Return Decision("allow" | "deny", reason, source)."""
        # >>> LAB 3: Implement steps 2-6 in order. Return as soon as one step decides.
        # | deny rule -> Decision("deny", ..., "deny_rule")
        # | ask rule  -> self._approve(..., "ask_rule")
        # | mode: bypassPermissions -> allow ("mode"); plan -> allow read_only, deny the rest ("mode");
        # |       acceptEdits -> allow tools in EDIT_TOOLS ("mode")
        # | allow rule -> allow ("allow_rule"); read_only -> allow ("read_only")
        # | dontAsk -> deny ("mode"); otherwise -> self._approve(..., "approver")
        for rule in self.deny:
            if rule_matches(rule, tool_name, tool_input):
                return Decision("deny", f"blocked by deny rule {rule}", "deny_rule")
        for rule in self.ask:
            if rule_matches(rule, tool_name, tool_input):
                return self._approve(tool_name, tool_input, f"ask rule {rule}", "ask_rule")
        if self.mode == "bypassPermissions":
            return Decision("allow", "bypassPermissions mode", "mode")
        if self.mode == "plan":
            if read_only:
                return Decision("allow", "read-only tool in plan mode", "mode")
            return Decision("deny", "plan mode: no changes allowed, propose the change instead", "mode")
        if self.mode == "acceptEdits" and tool_name in EDIT_TOOLS:
            return Decision("allow", "acceptEdits mode", "mode")
        for rule in self.allow:
            if rule_matches(rule, tool_name, tool_input):
                return Decision("allow", f"allowed by rule {rule}", "allow_rule")
        if read_only:
            return Decision("allow", "read-only tool", "read_only")
        if self.mode == "dontAsk":
            return Decision("deny", f"dontAsk mode: {tool_name} is not pre-approved", "mode")
        return self._approve(tool_name, tool_input, f"{tool_name} is not pre-approved", "approver")
        # <<< LAB 3
