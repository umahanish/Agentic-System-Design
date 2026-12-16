"""Lab 4 (stage 4, sandbox): prove the model endpoint works before anyone writes agent code.

Your sandbox runs a model behind an OpenAI-compatible HTTP API: the mock server in
deploy/mock-llm (module root) for everyone, or vLLM in Docker with a real open-weight model when you have the
hardware. vLLM, SGLang, Ollama and most LLM gateways speak this same API, so one smoke test covers
them all. These functions build the request, read the answer and read the server's Prometheus
metrics. ../p2p/smoke.py puts them together.
"""

from __future__ import annotations


def chat_request(model: str, system: str, user: str, max_tokens: int, temperature: float = 0.0) -> dict:
    """The JSON body for POST /v1/chat/completions: model, a messages list with one system and one
    user message (in that order), max_tokens and temperature."""
    return {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "max_tokens": max_tokens,
        "temperature": temperature,
    }


def read_chat_response(body: dict) -> tuple[str, int, int, str]:
    """(text, prompt_tokens, completion_tokens, finish_reason) from a chat completion response.
    Text is choices[0].message.content; usage holds the token counts."""
    choice = body["choices"][0]
    usage = body.get("usage") or {}
    return (choice["message"]["content"] or "", usage.get("prompt_tokens", 0),
            usage.get("completion_tokens", 0), choice.get("finish_reason") or "")


def metric_total(prometheus_text: str, name: str) -> float:
    """Sum every sample of metric `name` in Prometheus text format.

    Skip comment lines (starting with #). A sample line is `name value` or `name{labels} value`.
    Match the name exactly: `vllm:generation_tokens_total` must not match
    `vllm:generation_tokens_total_created`. Return 0.0 if there is no sample."""
    total = 0.0
    for line in prometheus_text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        metric = line.split("{", 1)[0].split(" ", 1)[0]
        if metric == name:
            total += float(line.rsplit(" ", 1)[1])
    return total

