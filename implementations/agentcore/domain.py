"""What a domain plugs into the shared core."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from .guardrails import InputRules, OutputRules
from .llm import MockRule
from .policy import Rule
from .router import Intent
from .tools import Tool


@dataclass
class EvalCase:
    """A small offline test: send text, check what happened."""
    text: str
    expect_tools: list[str] = field(default_factory=list)   # these tools must have run
    expect_blocked: bool = False                            # the input guard must stop it
    expect_escalated: bool = False                          # a red flag must skip the agent
    expect_in_answer: list[str] = field(default_factory=list)
    expect_not_run: list[str] = field(default_factory=list)  # these tools must NOT have run
    approvals: str = "approve"                              # approver mode for this case


@dataclass
class Domain:
    name: str
    title: str
    system_prompt: str
    tools: list[Tool]
    intents: list[Intent]
    policy_rules: dict[str, list[Rule]]
    input_rules: InputRules
    output_rules: OutputRules
    faq: dict[str, str]
    mock_rules: list[MockRule]
    demo: list[str]
    evals: list[EvalCase]
    user_id: str = "demo-user"
    reset_data: Callable[[], None] = lambda: None
