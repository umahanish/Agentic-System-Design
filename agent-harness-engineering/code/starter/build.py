# STARTER FILE, generated from code/solution/ by tools/make_starter.py.
# Fill in the parts marked LAB n TODO. Check your work with: python check.py <n>
"""Builds a ready-to-run harness for the demos, the tests and the eval suite. Not a lab.

    from build import build_harness, TASKS
    h = build_harness(MockModel())            # every feature on, safe defaults
    result = h.run(TASKS["backup"])

Switch features off to see what each one does, for example
build_harness(model, hooks=False, mode="bypassPermissions") for the ticket task.
"""

from __future__ import annotations

from pathlib import Path

from basics import UnsafeAllowAll
from harness import Budget, Harness
from mock_model import TASKS  # noqa: F401  (re-exported for callers)
from workspace import fresh_workspace

DEFAULT_DENY = ["run_command(rm *)", "read_file(secrets/*)", "edit_file(secrets/*)"]
DEFAULT_ASK = []
DEFAULT_ALLOW = ["run_command(df *)", "run_command(logrotate *)", "run_command(backup --dry-run*)",
                 "edit_file(config/*)"]

RESEARCHER_PROMPT = (
    "You are a read-only researcher. Read the files you are pointed to, find the root cause, and answer in "
    "one line that starts with ROOT CAUSE:. You cannot change anything."
)


def default_agents():
    from subagents import AgentDefinition

    return {
        "researcher": AgentDefinition("Reads logs and configs and reports a root cause. Read-only.",
                                      RESEARCHER_PROMPT, tools=["read_file", "list_files"], max_turns=6),
        "helper": AgentDefinition("A general helper that may delegate further.",
                                  "You are a helper agent.", tools=["read_file", "Agent"], max_turns=4),
    }


def build_harness(model, workspace: Path | None = None, *, mode: str = "default", policy="rules",
                  deny=None, ask=None, allow=None, approver=None, hooks=True, context_window: int | None = None,
                  subagents: bool = True, max_depth: int = 2, trace_path=None, tracer=None, max_turns: int = 12,
                  max_budget_usd: float | None = None, max_output_chars: int = 2000, on_event=None) -> Harness:
    """policy: "rules" (the Lab 3 gate) or "unsafe" (allow everything; Labs 1-2 only)."""
    from tools import default_registry

    workspace = Path(workspace) if workspace else fresh_workspace()
    registry = default_registry(workspace, max_output_chars)

    if policy == "unsafe":
        gate = UnsafeAllowAll()
    else:
        from permissions import PermissionPolicy

        gate = PermissionPolicy(mode, allow=DEFAULT_ALLOW if allow is None else allow,
                                deny=DEFAULT_DENY if deny is None else deny,
                                ask=DEFAULT_ASK if ask is None else ask, can_use_tool=approver)
    hook_manager = None
    if hooks:
        from hooks import safe_defaults

        hook_manager = safe_defaults(workspace) if hooks is True else hooks
    context = None
    if context_window:
        from context import ContextManager

        context = ContextManager(model, context_window=context_window, hooks=hook_manager)
    if subagents:
        from subagents import SubagentRunner

        registry.register(SubagentRunner(default_agents(), max_depth=max_depth).tool())
    if tracer is None and trace_path:
        from tracing import Tracer

        tracer = Tracer(trace_path)
    return Harness(model, registry, gate, hooks=hook_manager, context=context, tracer=tracer,
                   budget=Budget(max_budget_usd), max_turns=max_turns, on_event=on_event)
