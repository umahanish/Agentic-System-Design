#!/usr/bin/env python3
"""A tiny OpenAI-compatible model server for labs, CI and failure drills. Standard library only.

It speaks the same API as vLLM, SGLang, Ollama and most LLM gateways, so code you test against it
runs unchanged against a real model:

    GET  /health                 200 when ready
    GET  /v1/models              the one served model
    POST /v1/chat/completions    a short, deterministic answer with token usage
    GET  /metrics                Prometheus counters with the same names vLLM uses
    POST /admin/fault            change latency, errors and rate limits while it runs (drills)

It is not a language model. It answers from a few banking keywords so the lab agent has something
sensible to show. Run it:

    python3 server.py --port 8000
    docker build -t mock-llm . && docker run --rm -p 8000:8000 mock-llm

Settings (flags or environment): MOCK_MODEL, MOCK_LATENCY_MS (time to first token),
MOCK_TPOT_MS (time per output token), MOCK_ERROR_RATE (0..1, returns 500), MOCK_RATE_LIMIT_RPS
(above it returns 429 with Retry-After), MOCK_MAX_CONCURRENCY (requests served at once, like a
GPU's batch slots; the rest queue, so latency climbs under load; 0 means no limit), MOCK_API_KEY
(if set, requests need "Bearer <key>").
"""

from __future__ import annotations

import argparse
import json
import os
import random
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SUCCESS = "vllm:request_success_total"
JSON = "application/json"

ANSWERS = (
    ("balance", "Your current balance is shown in the Accounts tab. I can read it for you after you sign in."),
    ("transfer", "I can prepare that transfer. You will confirm it with a one-time code before it is sent."),
    ("cheque", "I can order a cheque book to the address on your account."),
    ("card", "I can freeze the card now. A new card takes 3 to 5 working days."),
    ("fraud", "I am connecting you to the fraud team now. Please do not share your PIN with anyone."),
)
DEFAULT_ANSWER = "I can help with balances, transfers, cards and cheque books."


def words(text: str) -> int:
    """A rough token count: about 1.3 tokens per English word. Good enough for a mock."""
    return max(1, round(len(text.split()) * 1.3))


class State:
    def __init__(self, model: str, latency_ms: float, tpot_ms: float, error_rate: float, rate_limit_rps: float,
                 max_concurrency: int, api_key: str, seed: int = 7):
        self.model, self.latency_ms, self.tpot_ms = model, latency_ms, tpot_ms
        self.error_rate, self.rate_limit_rps, self.api_key = error_rate, rate_limit_rps, api_key
        self.lock = threading.Lock()
        self.max_concurrency = int(max_concurrency)
        self.slots = threading.Semaphore(self.max_concurrency) if self.max_concurrency > 0 else None
        self.rng = random.Random(seed)
        self.window: list[float] = []
        self.counters = {SUCCESS: 0, "vllm:prompt_tokens_total": 0,
                         "vllm:generation_tokens_total": 0, "mock:errors_total": 0, "mock:rate_limited_total": 0}
        self.running = 0
        self.ttft_count = 0
        self.ttft_sum = 0.0

    def admit(self) -> str:
        """'ok', 'error' or 'limited' for a new request, under the lock."""
        with self.lock:
            now = time.monotonic()
            self.window = [t for t in self.window if now - t < 1.0]
            if self.rate_limit_rps and len(self.window) >= self.rate_limit_rps:
                self.counters["mock:rate_limited_total"] += 1
                return "limited"
            self.window.append(now)
            if self.error_rate and self.rng.random() < self.error_rate:
                self.counters["mock:errors_total"] += 1
                return "error"
            self.running += 1
            return "ok"

    def metrics(self) -> str:
        with self.lock:
            lines = [f'{k}{{model_name="{self.model}"}} {float(v)}' for k, v in self.counters.items()]
            lines.extend([
                f'vllm:num_requests_running{{model_name="{self.model}"}} {float(self.running)}',
                f'vllm:time_to_first_token_seconds_count{{model_name="{self.model}"}} {float(self.ttft_count)}',
                f'vllm:time_to_first_token_seconds_sum{{model_name="{self.model}"}} {self.ttft_sum}',
            ])
        return "# Mock LLM server metrics (names follow vLLM)\n" + "\n".join(lines) + "\n"


def answer_for(messages: list[dict]) -> str:
    user = next((m.get("content", "") for m in reversed(messages) if m.get("role") == "user"), "")
    low = str(user).lower()
    return next((a for key, a in ANSWERS if key in low), DEFAULT_ANSWER)


FAULT_KEYS = ("latency_ms", "tpot_ms", "error_rate", "rate_limit_rps")


def admin_fault(state: State, body: dict, client: str) -> tuple[int, dict]:
    """Change the injected faults. Local callers only: this is a teaching switch, not an API."""
    if client not in ("127.0.0.1", "::1"):
        return 403, {"error": {"message": "admin is local only"}}
    with state.lock:
        for key in FAULT_KEYS:
            if key in body:
                setattr(state, key, float(body[key]))
        return 200, {k: getattr(state, k) for k in FAULT_KEYS}


def cut_to_limit(text: str, max_tokens: int) -> tuple[str, int, str]:
    """Return (text, completion tokens, finish reason), cut to max_tokens like a real server."""
    completion = words(text)
    if completion <= max_tokens:
        return text, completion, "stop"
    keep = max(1, int(max_tokens / 1.3))
    return " ".join(text.split()[:keep]), max_tokens, "length"


def generate(state: State, completion: int) -> None:
    """Wait as a model server would: queue for a slot, then first token, then one gap per token."""
    queued = time.monotonic()
    if state.slots:
        state.slots.acquire()  # wait for a free slot, as a full GPU batch would make you wait
    try:
        time.sleep(state.latency_ms / 1000)
        with state.lock:
            state.ttft_count += 1
            state.ttft_sum += time.monotonic() - queued
        time.sleep(completion * state.tpot_ms / 1000)
    finally:
        if state.slots:
            state.slots.release()


def complete(state: State, body: dict) -> dict:
    """One chat completion in the OpenAI response shape."""
    messages = body.get("messages") or []
    text, completion, finish = cut_to_limit(answer_for(messages), int(body.get("max_tokens") or 256))
    prompt = sum(words(str(m.get("content", ""))) for m in messages)
    generate(state, completion)
    with state.lock:
        state.counters[SUCCESS] += 1
        state.counters["vllm:prompt_tokens_total"] += prompt
        state.counters["vllm:generation_tokens_total"] += completion
        served = state.counters[SUCCESS]
    return {
        "id": f"chatcmpl-mock-{served}",
        "object": "chat.completion", "created": int(time.time()), "model": state.model,
        "choices": [{"index": 0, "message": {"role": "assistant", "content": text}, "finish_reason": finish}],
        "usage": {"prompt_tokens": prompt, "completion_tokens": completion, "total_tokens": prompt + completion},
    }


def refuse(state: State, body: dict, authorised: bool) -> tuple[int, dict, dict] | None:
    """(status, body, headers) for a chat request that must fail, or None if it may run
    (it then holds a running slot)."""
    if not authorised:
        return 401, {"error": {"message": "missing or wrong API key", "type": "auth"}}, {}
    if body.get("model") != state.model:
        return 404, {"error": {"message": f"model {body.get('model')!r} not served"}}, {}
    verdict = state.admit()
    if verdict == "limited":
        return 429, {"error": {"message": "rate limited", "type": "rate_limit"}}, {"Retry-After": "1"}
    if verdict == "error":
        return 500, {"error": {"message": "injected fault", "type": "server_error"}}, {}
    return None


def encode(body, ctype: str) -> bytes:
    if isinstance(body, bytes):
        return body
    return json.dumps(body).encode() if ctype == JSON else str(body).encode()


def make_handler(state: State):
    class Handler(BaseHTTPRequestHandler):
        server_version = "mock-llm/1.0"

        def log_message(self, *_):  # keep lab output clean
            pass

        def send(self, status: int, body, ctype: str = JSON, headers: dict | None = None):
            data = encode(body, ctype)
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            for k, v in (headers or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def authorised(self) -> bool:
            return not state.api_key or self.headers.get("Authorization") == f"Bearer {state.api_key}"

        def do_GET(self):
            if self.path == "/health":
                return self.send(200, b"", "text/plain")
            if self.path == "/metrics":
                return self.send(200, state.metrics(), "text/plain; version=0.0.4")
            if not self.authorised():
                return self.send(401, {"error": {"message": "missing or wrong API key", "type": "auth"}})
            if self.path == "/v1/models":
                return self.send(200, {"object": "list", "data": [{"id": state.model, "object": "model",
                                                                    "owned_by": "mock"}]})
            self.send(404, {"error": {"message": "not found"}})

        def do_POST(self):
            length = int(self.headers.get("Content-Length") or 0)
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except json.JSONDecodeError:
                return self.send(400, {"error": {"message": "body is not JSON"}})
            if self.path == "/admin/fault":
                return self.send(*admin_fault(state, body, self.client_address[0]))
            if self.path != "/v1/chat/completions":
                return self.send(404, {"error": {"message": "not found"}})
            refusal = refuse(state, body, self.authorised())
            if refusal:
                status, error, headers = refusal
                return self.send(status, error, headers=headers)
            try:
                self.send(200, complete(state, body))
            finally:
                with state.lock:
                    state.running -= 1

    return Handler


def serve(port: int = 8000, host: str = "127.0.0.1", **settings) -> ThreadingHTTPServer:
    """Start the server in a background thread and return it (port 0 picks a free port).
    Call .shutdown() to stop it. Used by the labs and the tests."""
    state = State(**{**defaults(), **settings})
    httpd = ThreadingHTTPServer((host, port), make_handler(state))
    httpd.daemon_threads = True
    httpd.state = state
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def defaults() -> dict:
    env = os.environ.get
    return {"model": env("MOCK_MODEL", "bank-selfhosted"), "latency_ms": float(env("MOCK_LATENCY_MS", "40")),
            "tpot_ms": float(env("MOCK_TPOT_MS", "2")), "error_rate": float(env("MOCK_ERROR_RATE", "0")),
            "rate_limit_rps": float(env("MOCK_RATE_LIMIT_RPS", "0")),
            "max_concurrency": int(env("MOCK_MAX_CONCURRENCY", "0")), "api_key": env("MOCK_API_KEY", "")}


def main() -> None:
    d = defaults()
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--host", default=os.environ.get("MOCK_HOST", "127.0.0.1"),
                   help="0.0.0.0 inside a container; 127.0.0.1 on your laptop")
    p.add_argument("--port", type=int, default=int(os.environ.get("MOCK_PORT", "8000")))
    for key, value in d.items():
        p.add_argument("--" + key.replace("_", "-"), type=type(value), default=value)
    a = p.parse_args()
    httpd = serve(a.port, a.host, **{k: getattr(a, k) for k in d})
    print(f"mock LLM serving {a.model!r} on http://{a.host}:{httpd.server_address[1]} (Ctrl+C to stop)", flush=True)
    try:
        threading.Event().wait()
    except KeyboardInterrupt:
        httpd.shutdown()


if __name__ == "__main__":
    main()
