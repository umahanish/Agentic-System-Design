"""agentcore: the shared, domain-independent parts of a production agent.

One small file per component of the reference architecture:

  guardrails.py  input and output guardrails, PII tokenization vault
  cache.py       semantic cache
  router.py      intent and model-tier router
  agent.py       orchestrator and agent loop with budgets
  tools.py       tool registry and tool gateway (schemas, idempotency)
  policy.py      approval levels L0 to L4
  hitl.py        human approval requests
  audit.py       JSON trace per step
  llm.py         Claude API client and an offline mock
"""

from .agent import Agent, AgentResult
from .audit import AuditLog
from .config import Settings
from .domain import Domain, EvalCase
from .hitl import ApprovalQueue
from .llm import ClaudeLLM, MockLLM, MockRule
from .policy import Decision, decision_for_level
from .router import Intent
from .tools import Session, Tool, ToolContext

__all__ = [
    "Agent", "AgentResult", "AuditLog", "Settings", "Domain", "EvalCase", "ApprovalQueue",
    "ClaudeLLM", "MockLLM", "MockRule", "Decision", "decision_for_level", "Intent", "Session",
    "Tool", "ToolContext",
]
