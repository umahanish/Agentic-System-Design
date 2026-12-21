"""Model access: the real Claude API, or an offline mock for class demos and tests.

Both return objects with the same shape (content blocks, stop_reason, usage),
so the agent code does not change between them.
"""

from __future__ import annotations

import importlib
import json
import uuid
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, Callable

from .config import Settings

# Models that support the server-side refusal fallback (beta). Haiku-class models do not.
FALLBACK_MODELS = {"claude-sonnet-5-5", "claude-fable-5-2"}
FALLBACK_BETA = "server-side-fallback-2026-07-01"


PROVIDERS = ("anthropic", "bedrock", "vertex", "foundry")


def make_client(settings: Settings, sdk: Any = None) -> Any:
    """The SDK client for settings.llm_provider. Each one exposes the same messages.create().

    anthropic: ANTHROPIC_API_KEY or an `ant auth login` profile.
    bedrock:   AWS credentials from the environment (EKS Pod Identity in the cluster), model ids
               such as anthropic.claude-sonnet-5-5.
    vertex:    Google Application Default Credentials (Workload Identity Federation for GKE).
    foundry:   ANTHROPIC_FOUNDRY_RESOURCE plus ANTHROPIC_FOUNDRY_API_KEY, or FOUNDRY_AUTH=entra.
    """
    lib = sdk if sdk is not None else importlib.import_module("anthropic")  # lazy: the mock needs no package
    provider = settings.llm_provider
    if provider == "anthropic":
        return lib.Anthropic(max_retries=3)
    if provider == "bedrock":
        return lib.AnthropicBedrockMantle(aws_region=settings.aws_region or None)
    if provider == "vertex":
        return lib.AnthropicVertex(project_id=settings.vertex_project_id, region=settings.vertex_region)
    if provider == "foundry":
        if settings.foundry_auth == "entra":
            from azure.identity import DefaultAzureCredential, get_bearer_token_provider

            tokens = get_bearer_token_provider(DefaultAzureCredential(), "https://ai.azure.com/.default")
            return lib.AnthropicFoundry(azure_ad_token_provider=tokens)
        return lib.AnthropicFoundry()
    raise ValueError(f"LLM_PROVIDER must be one of {', '.join(PROVIDERS)}, not {provider!r}")


class ClaudeLLM:
    """Calls the Messages API with the anthropic Python SDK, on the Claude API or a cloud platform."""

    def __init__(self, settings: Settings, sdk: Any = None):
        self.client = make_client(settings, sdk)
        self.settings = settings

    def create(self, *, model: str, system: str, messages: list[dict[str, Any]],
               tools: list[dict[str, Any]], effort: str) -> Any:
        kwargs: dict[str, Any] = dict(
            model=model,
            max_tokens=self.settings.max_tokens,
            # A stable system prompt marked for caching: later turns reuse it at a fraction of the cost.
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=messages,
            tools=tools,
            output_config={"effort": effort},
        )
        # The server-side fallback is a Claude API feature; the cloud platforms do not offer it.
        if self.settings.llm_provider == "anthropic" and self.settings.use_fallbacks and model in FALLBACK_MODELS:
            # If the model declines for a safety reason, the API can retry on a fallback model in the same call.
            return self.client.beta.messages.create(betas=[FALLBACK_BETA], fallbacks="default", **kwargs)
        return self.client.messages.create(**kwargs)


# ---------------------------------------------------------------------------
# Offline mock
# ---------------------------------------------------------------------------


@dataclass
class MockRule:
    """When the user's message matches, call these tools in order, then answer."""
    keywords: list[str]                                              # any of these words matches
    steps: list[tuple[str, Callable[[str, list[dict]], dict] | dict]]  # (tool name, input or input builder)
    answer: Callable[[str, list[dict]], str]


def _block(**kw: Any) -> SimpleNamespace:
    return SimpleNamespace(**kw)


class MockLLM:
    """A scripted stand-in for the model.

    It is not intelligent: it follows the domain's mock rules. That is enough to
    run every other part of the system for real (guardrails, router, policy,
    approvals, idempotency, audit) with no API key and no cost.
    """

    def __init__(self, rules: list[MockRule], fallback_answer: str):
        self.rules = rules
        self.fallback_answer = fallback_answer
        self.calls = 0

    @staticmethod
    def _current_turn(messages: list[dict[str, Any]]) -> tuple[str, list[dict[str, Any]]]:
        user_idx = max(i for i, m in enumerate(messages) if m["role"] == "user" and isinstance(m["content"], str))
        user_text = messages[user_idx]["content"]
        results: list[dict[str, Any]] = []
        for m in messages[user_idx + 1:]:
            if m["role"] == "user" and isinstance(m["content"], list):
                for r in m["content"]:
                    if r.get("type") == "tool_result":
                        if r.get("is_error"):
                            results.append({"error": r["content"]})
                        else:
                            try:
                                results.append(json.loads(r["content"]))
                            except (TypeError, ValueError):
                                results.append({"text": r["content"]})
        return user_text, results

    def create(self, *, model: str, system: str, messages: list[dict[str, Any]],
               tools: list[dict[str, Any]], effort: str) -> Any:
        self.calls += 1
        user_text, results = self._current_turn(messages)
        lowered = user_text.lower()
        rule = next((r for r in self.rules if any(k in lowered for k in r.keywords)), None)
        usage = SimpleNamespace(input_tokens=0, output_tokens=0)
        if rule is None:
            return SimpleNamespace(content=[_block(type="text", text=self.fallback_answer)],
                                   stop_reason="end_turn", usage=usage, model=f"mock:{model}")
        stopped = bool(results) and "error" in results[-1]
        if len(results) < len(rule.steps) and not stopped:
            name, spec = rule.steps[len(results)]
            tool_input = spec(user_text, results) if callable(spec) else dict(spec)
            block = _block(type="tool_use", id=f"toolu_mock_{uuid.uuid4().hex[:10]}", name=name, input=tool_input)
            return SimpleNamespace(content=[block], stop_reason="tool_use", usage=usage, model=f"mock:{model}")
        return SimpleNamespace(content=[_block(type="text", text=rule.answer(user_text, results))],
                               stop_reason="end_turn", usage=usage, model=f"mock:{model}")
