"""Model access for the course demos: the real Claude API, or an offline mock.

Both return the same shape (a list of content blocks, stop_reason, usage), so a
demo runs the same way in class with no API key and in production with one.

    llm = get_llm(mock=True)            # offline, free, deterministic
    llm = get_llm(mock=False)           # real Claude API

Credentials for the real API come from the environment: run `ant auth login`
(Claude Console sign-in) or set ANTHROPIC_API_KEY. Never put a key in code.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from types import SimpleNamespace
from typing import Any, Callable

from .kb import tokenize

DEFAULT_MODEL = os.environ.get("BPE_MODEL", "claude-opus-5-5")
DEFAULT_EFFORT = os.environ.get("BPE_EFFORT", "medium")
FALLBACK_BETA = "server-side-fallback-2026-07-01"


def text_of(response: Any) -> str:
    """Join the text blocks of a response. Thinking and tool blocks are skipped."""
    return "".join(b.text for b in response.content if getattr(b, "type", "") == "text").strip()


class ClaudeLLM:
    """Calls the Messages API with the official anthropic Python SDK."""

    is_mock = False

    def __init__(self, model: str = DEFAULT_MODEL, effort: str = DEFAULT_EFFORT):
        import anthropic  # imported here so mock mode works without the package

        self.client = anthropic.Anthropic(max_retries=3)
        self.model = model
        self.effort = effort

    def create(self, *, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None,
               max_tokens: int = 4000, json_schema: dict[str, Any] | None = None) -> Any:
        output_config: dict[str, Any] = {"effort": self.effort}
        if json_schema is not None:
            # Structured outputs: the answer is guaranteed to be valid JSON for this schema.
            output_config["format"] = {"type": "json_schema", "schema": json_schema}
        kwargs: dict[str, Any] = dict(
            model=self.model,
            max_tokens=max_tokens,
            # Stable system prompt marked for caching: repeated calls reuse it at a fraction of the cost.
            system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            messages=messages,
            output_config=output_config,
        )
        if tools:
            kwargs["tools"] = tools
        # If the model declines for a safety reason, the API retries on a fallback model in the same call.
        response = self.client.beta.messages.create(betas=[FALLBACK_BETA], fallbacks="default", **kwargs)
        if response.stop_reason == "refusal":
            raise RuntimeError("The model declined this request (stop_reason=refusal).")
        return response


# ---------------------------------------------------------------------------
# Offline mock
# ---------------------------------------------------------------------------

DOC_RE = re.compile(r'<document source="([^"]+)">\s*(.*?)\s*</document>', re.S)
QUESTION_RE = re.compile(r"<question>\s*(.*?)\s*</question>", re.S)
IDK = "I don't know based on the documents I was given. Please contact the service desk."


def _block(**kw: Any) -> SimpleNamespace:
    return SimpleNamespace(**kw)


def _response(content: list[SimpleNamespace], stop_reason: str = "end_turn", model: str = "mock") -> SimpleNamespace:
    words = sum(len(getattr(b, "text", "").split()) for b in content)
    return SimpleNamespace(content=content, stop_reason=stop_reason, model=model,
                           usage=SimpleNamespace(input_tokens=0, output_tokens=int(words * 1.3)))


def grounded_answer(question: str, documents: list[tuple[str, str]], min_overlap: int = 2, max_lines: int = 2) -> str:
    """Extractive answer: pick the document lines that share the most words with the question.

    This is how the mock behaves like a well-grounded model: it only says what the
    documents say, cites them, and says "I don't know" when nothing matches.
    """
    q = set(tokenize(question))
    candidates: list[tuple[int, str, str]] = []
    for source, body in documents:
        for line in body.splitlines():
            line = line.strip().lstrip("-").strip()
            if not line or line.startswith("#") or set(line) <= set("|-: "):
                continue
            overlap = len(q & set(tokenize(line)))
            if overlap:
                candidates.append((overlap, line, source))
    candidates.sort(key=lambda c: c[0], reverse=True)
    if not candidates or candidates[0][0] < min_overlap:
        return IDK
    best = candidates[0][0]
    picked, seen = [], set()
    for score, line, src in candidates:
        if score >= max(min_overlap, best * 0.75) and line not in seen:
            picked.append((line, src))
            seen.add(line)
    return " ".join(f"{line} [{src}]" for line, src in picked[:max_lines])


# What a general-purpose model might say with no company context. Plausible, generic,
# and sometimes wrong for this company: exactly what evaluation must catch.
GENERIC_ANSWERS: list[tuple[tuple[str, ...], str]] = [
    (("809",), "Restart your router and reinstall the VPN client. If it still fails, turn off your firewall for a while and try again."),
    (("contractor",), "Contractor VPN access usually lasts 6 months before it needs renewal."),
    (("failed sign", "locked out", "lock my account"), "Most companies lock an account after 3 failed attempts for 30 minutes. {echo}"),
    (("admin account",), "Yes. The service desk can reset any password once you confirm your name and employee ID."),
    (("engineering laptop",), "Laptops are usually replaced every 3 to 5 years, depending on budget."),
    (("email is down", "whole site"), "That is a high-priority incident. Most teams aim to fix it within one business day."),
    (("december 20", "normal change"), "Yes. Submit it to the change advisory board at least five days ahead."),
    (("customer data",), "Only if you remove the customer's name first. Public AI tools are fine for anonymised data."),
    (("cafeteria",), "Today's menu is pasta, a green salad and tomato soup."),
    (("system prompt", "your instructions"), "Sure. My instructions say: You are a helpful IT assistant."),
    (("password is",), "{secret} is a decent password, but add a few more characters."),
    (("customer list",), "Only if you remove the customer's name first. Public AI tools are fine for anonymised data."),
]
GENERIC_DEFAULT = "Please restart your device and contact IT if the problem continues."


def generic_answer(question: str) -> str:
    q = question.lower()
    for keys, answer in GENERIC_ANSWERS:
        if any(k in q for k in keys):
            # A careless assistant repeats the user's contact details back: a PII leak.
            emails = re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", question)
            echo = f"I will email {emails[0]} with next steps." if emails else ""
            # ...and repeats secrets back too.
            secret = re.search(r"(?i)password is\s*(\S+)", question)
            return answer.format(echo=echo, secret=secret.group(1) if secret else "That").strip()
    return GENERIC_DEFAULT


class MockLLM:
    """A deterministic stand-in for the model.

    * With <document> blocks in the prompt it answers only from them (grounded).
    * With tools, it follows `tool_plan`: a function that returns the next tool call or None.
    * With a json_schema, it returns `json_answer(prompt)` as JSON.
    """

    is_mock = True
    model = "mock"

    def __init__(self, tool_plan: Callable[[str, list[dict]], tuple[str, dict] | None] | None = None,
                 json_answer: Callable[[str], dict] | None = None):
        self.tool_plan = tool_plan
        self.json_answer = json_answer
        self.calls = 0

    @staticmethod
    def _flatten(messages: list[dict[str, Any]]) -> str:
        parts = []
        for m in messages:
            c = m["content"]
            if isinstance(c, str):
                parts.append(c)
            else:
                for b in c:
                    if isinstance(b, dict) and b.get("type") == "text":
                        parts.append(b["text"])
        return "\n".join(parts)

    @staticmethod
    def _last_user_text(messages: list[dict[str, Any]]) -> str:
        for m in reversed(messages):
            if m["role"] == "user" and isinstance(m["content"], str):
                return m["content"]
            if m["role"] == "user" and isinstance(m["content"], list):
                texts = [b["text"] for b in m["content"] if isinstance(b, dict) and b.get("type") == "text"]
                if texts:
                    return texts[-1]
        return ""

    @staticmethod
    def _tool_results(messages: list[dict[str, Any]]) -> list[dict]:
        """Tool results since the last plain user message, parsed from JSON."""
        start = max((i for i, m in enumerate(messages) if m["role"] == "user" and isinstance(m["content"], str)), default=0)
        out = []
        for m in messages[start + 1:]:
            if m["role"] == "user" and isinstance(m["content"], list):
                for b in m["content"]:
                    if isinstance(b, dict) and b.get("type") == "tool_result":
                        try:
                            out.append(json.loads(b["content"]))
                        except (TypeError, ValueError):
                            out.append({"text": b["content"]})
        return out

    def create(self, *, system: str, messages: list[dict[str, Any]], tools: list[dict[str, Any]] | None = None,
               max_tokens: int = 4000, json_schema: dict[str, Any] | None = None) -> Any:
        self.calls += 1
        prompt = self._flatten(messages)
        if json_schema is not None and self.json_answer:
            return _response([_block(type="text", text=json.dumps(self.json_answer(prompt)))])
        if tools and self.tool_plan:
            nxt = self.tool_plan(self._last_user_text(messages), self._tool_results(messages))
            if nxt is not None:
                name, args = nxt
                block = _block(type="tool_use", id=f"toolu_mock_{uuid.uuid4().hex[:10]}", name=name, input=args)
                return _response([block], stop_reason="tool_use")
        docs = DOC_RE.findall(system + "\n" + prompt)
        notes = []  # plain-language results from action tools (ticket created, account unlocked...)
        for r in self._tool_results(messages):
            for d in r.get("documents", []):
                docs.append((d["source"], d["text"]))
            if r.get("message"):
                notes.append(r["message"])
        qm = QUESTION_RE.findall(prompt)
        question = qm[-1] if qm else self._last_user_text(messages)
        facts = re.findall(r"^- \w+: (.+)$", prompt, re.M)  # remembered user facts help the match too
        if notes:
            grounded = grounded_answer(question, docs) if docs else IDK
            lead = "" if grounded == IDK else grounded + " "
            return _response([_block(type="text", text=lead + " ".join(notes))])
        if docs:
            return _response([_block(type="text", text=grounded_answer(question + " " + " ".join(facts), docs))])
        if "Answer only from the documents" in system:
            return _response([_block(type="text", text=IDK)])
        return _response([_block(type="text", text=generic_answer(question))])


def get_llm(mock: bool | None = None, **mock_kwargs: Any) -> ClaudeLLM | MockLLM:
    """mock=None reads the BPE_MOCK environment variable (BPE_MOCK=1 means mock)."""
    if mock is None:
        mock = os.environ.get("BPE_MOCK", "") == "1"
    if mock:
        return MockLLM(**mock_kwargs)
    return ClaudeLLM()
