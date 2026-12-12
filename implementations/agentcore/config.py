"""Settings for the starter agents. Every value can be changed with an environment variable."""

from __future__ import annotations

import os
from dataclasses import dataclass, field


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass
class Settings:
    # Balanced tier: multi-step tool use. Small tier: simple lookups and FAQs.
    agent_model: str = field(default_factory=lambda: os.getenv("AGENT_MODEL", "claude-sonnet-5-5"))
    fast_model: str = field(default_factory=lambda: os.getenv("FAST_MODEL", "claude-haiku-5-5"))
    # Effort controls how much the model thinks. "medium" is a good start for tool-using agents.
    effort: str = field(default_factory=lambda: os.getenv("AGENT_EFFORT", "medium"))
    fast_effort: str = field(default_factory=lambda: os.getenv("FAST_EFFORT", "low"))
    max_tokens: int = field(default_factory=lambda: int(os.getenv("AGENT_MAX_TOKENS", "4096")))
    # Budgets stop a confused agent from looping forever.
    max_steps: int = field(default_factory=lambda: int(os.getenv("AGENT_MAX_STEPS", "8")))
    max_input_chars: int = field(default_factory=lambda: int(os.getenv("AGENT_MAX_INPUT_CHARS", "4000")))
    # Server-side refusal fallback (beta). Only used on models that support it.
    use_fallbacks: bool = field(default_factory=lambda: _env_bool("AGENT_USE_FALLBACKS", True))
    audit_path: str = field(default_factory=lambda: os.getenv("AGENT_AUDIT_PATH", "audit.jsonl"))
