"""Smoke test for any OpenAI-compatible model server: the mock, vLLM, SGLang, Ollama or a gateway.

    python3 -m p2p.smoke --base-url http://127.0.0.1:8000 --model bank-selfhosted

Run it from labs/. It checks, in order: /health answers 200, /v1/models lists the model, a chat
completion returns text and token usage, and /metrics counts the tokens it just made. Exit code 0
only if every check passes, so CI and your Docker HEALTHCHECK scripts can use it.
"""

from __future__ import annotations

import argparse
import sys
import time

from p2p import lab
from p2p.httpjson import http_json


def smoke(base_url: str, model: str, token: str = "", timeout: float = 60.0) -> list[tuple[bool, str]]:
    l4 = lab.get("lab04")
    out: list[tuple[bool, str]] = []
    try:
        status, _ = http_json(f"{base_url}/health", timeout=timeout)
    except OSError as e:
        return [(False, f"/health did not answer: {e}. Is the server running on {base_url}?")]
    out.append((status == 200, f"/health returned {status}"))
    status, body = http_json(f"{base_url}/v1/models", timeout=timeout, token=token)
    ids = [m.get("id") for m in body.get("data", [])] if isinstance(body, dict) else []
    out.append((model in ids, f"/v1/models lists {ids} (want {model!r})"))
    before = metric(base_url, "vllm:generation_tokens_total", l4)
    started = time.perf_counter()
    status, body = http_json(f"{base_url}/v1/chat/completions",
                             l4.chat_request(model, "You are Brightly Bank's assistant. Be brief.",
                                             "What is my balance?", 32), timeout=timeout, token=token)
    ms = (time.perf_counter() - started) * 1000
    if status != 200 or not isinstance(body, dict):
        out.append((False, f"chat completion returned {status}: {str(body)[:200]}"))
        return out
    text, p_tok, c_tok, finish = l4.read_chat_response(body)
    out.append((bool(text) and c_tok > 0, f"chat completion in {ms:.0f} ms: {c_tok} tokens out, {p_tok} in, "
                                          f"finish={finish!r}, text={text[:60]!r}"))
    after = metric(base_url, "vllm:generation_tokens_total", l4)
    if after is None:
        out.append((True, "/metrics not available (skipped)"))
    else:
        out.append((after - before >= c_tok, f"/metrics generation_tokens_total went up by {after - before:g}"))
    return out


def metric(base_url: str, name: str, l4) -> float | None:
    try:
        status, text = http_json(f"{base_url}/metrics")
    except OSError:
        return None
    return l4.metric_total(text, name) if status == 200 and isinstance(text, str) else None


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Smoke-test an OpenAI-compatible model server.")
    p.add_argument("--base-url", default="http://127.0.0.1:8000")
    p.add_argument("--model", default="bank-selfhosted")
    p.add_argument("--token", default="", help="API key, if the server needs one")
    p.add_argument("--mine", action="store_true", help="use your exercises/lab04.py")
    a = p.parse_args(argv)
    lab.use("exercises" if a.mine else "solutions")
    results = smoke(a.base_url.rstrip("/"), a.model, a.token)
    for ok, line in results:
        print(("PASS  " if ok else "FAIL  ") + line)
    return 0 if all(ok for ok, _ in results) else 1


if __name__ == "__main__":
    sys.exit(main())
