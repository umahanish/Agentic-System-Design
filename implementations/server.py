"""A small HTTP API around one domain agent, using only the Python standard library.

    python server.py --domain banking --mock            # http://localhost:8080
    curl -s localhost:8080/chat -d '{"session_id": "s1", "message": "What is my balance?"}'

Production features you can switch on with environment variables (all optional):

  AUTH_MODE=hs256|jwks      check OAuth 2.0 bearer tokens (see agentcore/auth.py)
  RATE_LIMIT_PER_MINUTE     per-user request limit in this pod (default 20)
  DAILY_TOKEN_BUDGET        LLM tokens per user per day (default 200000)
  MAX_INFLIGHT              requests running at once in this pod; more get 503 (default 50)
  SESSION_TTL_SECONDS       forget idle conversations after this long (default 1800)
  SHUTDOWN_GRACE_SECONDS    on SIGTERM, stop taking new work and finish what is running (default 20)

Endpoints:

  POST /chat      {"session_id": "...", "message": "..."}  -> the agent's answer
  GET  /healthz   liveness: the process is up
  GET  /readyz    readiness: 503 while shutting down, so the load balancer stops sending traffic
  GET  /metrics   Prometheus metrics (requests, in-flight, latency, tokens) for dashboards and autoscaling

What a real deployment still adds (see 00-reference-architecture/05-production-readiness.md
and deploy/): an API gateway in front for the shared rate limit and the first token check,
many replicas behind a load balancer, sessions in Redis instead of this process, and a real
approval queue. Steps that need a human are declined here, because nobody is at a terminal.
"""

from __future__ import annotations

import argparse
import json
import os
import signal
import threading
import time
import uuid
from collections import OrderedDict
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from agentcore.auth import AuthError, TokenVerifier
from agentcore.ratelimit import DailyBudget, InflightLimiter, LimitSettings, TokenBucket
from domains import NAMES
from run import build

MAX_BODY = 16_000
LATENCY_BUCKETS = (0.1, 0.25, 0.5, 1, 2.5, 5, 10, 20, 40)


class Metrics:
    """Just enough Prometheus text format for dashboards and the autoscaler."""

    def __init__(self) -> None:
        self.lock = threading.Lock()
        self.requests: dict[tuple[str, str], int] = {}      # (http code, agent status) -> count
        self.latency_counts = [0] * (len(LATENCY_BUCKETS) + 1)
        self.latency_sum = 0.0
        self.tokens = {"input": 0, "output": 0}

    def observe(self, code: int, status: str, seconds: float, in_tok: int = 0, out_tok: int = 0) -> None:
        with self.lock:
            key = (str(code), status)
            self.requests[key] = self.requests.get(key, 0) + 1
            i = next((i for i, b in enumerate(LATENCY_BUCKETS) if seconds <= b), len(LATENCY_BUCKETS))
            self.latency_counts[i] += 1
            self.latency_sum += seconds
            self.tokens["input"] += in_tok
            self.tokens["output"] += out_tok

    def render(self, domain: str, inflight: int, draining: bool) -> str:
        lab = f'domain="{domain}"'
        lines = ["# TYPE agent_requests_total counter"]
        with self.lock:
            for (code, status), n in sorted(self.requests.items()):
                lines.append(f'agent_requests_total{{{lab},code="{code}",status="{status}"}} {n}')
            lines.append("# TYPE agent_request_seconds histogram")
            cum = 0
            for b, c in zip(LATENCY_BUCKETS, self.latency_counts):
                cum += c
                lines.append(f'agent_request_seconds_bucket{{{lab},le="{b}"}} {cum}')
            cum += self.latency_counts[-1]
            lines.append(f'agent_request_seconds_bucket{{{lab},le="+Inf"}} {cum}')
            lines.append(f"agent_request_seconds_sum{{{lab}}} {self.latency_sum:.3f}")
            lines.append(f"agent_request_seconds_count{{{lab}}} {cum}")
            lines.append("# TYPE agent_llm_tokens_total counter")
            for kind, n in self.tokens.items():
                lines.append(f'agent_llm_tokens_total{{{lab},kind="{kind}"}} {n}')
        lines.append("# TYPE agent_inflight_requests gauge")
        lines.append(f"agent_inflight_requests{{{lab}}} {inflight}")
        lines.append("# TYPE agent_draining gauge")
        lines.append(f"agent_draining{{{lab}}} {int(draining)}")
        return "\n".join(lines) + "\n"


class SessionStore:
    """Conversations keyed by (user, session id), so one user can never read another user's session.
    In production this lives in Redis, so any pod can serve the next message."""

    def __init__(self, agent, ttl_s: int, max_sessions: int = 10_000):
        self.agent, self.ttl_s, self.max_sessions = agent, ttl_s, max_sessions
        self._data: OrderedDict[tuple[str, str], tuple[float, object]] = OrderedDict()
        self._lock = threading.Lock()

    def get(self, user_id: str, session_id: str):
        now = time.time()
        with self._lock:
            key = (user_id, session_id)
            item = self._data.pop(key, None)
            if item and now - item[0] < self.ttl_s:
                session = item[1]
            else:
                session = self.agent.new_session()
                # The demo data belongs to one made-up customer. In a real system every tool call
                # is scoped to this authenticated subject, never to an id the model or user typed.
                session.facts["auth_sub"] = user_id
            self._data[key] = (now, session)
            while len(self._data) > self.max_sessions:
                self._data.popitem(last=False)
            return session


class App:
    def __init__(self, agent) -> None:
        self.agent = agent
        self.verifier = TokenVerifier()
        self.limits = LimitSettings()
        self.bucket = TokenBucket(self.limits.requests_per_minute, self.limits.burst)
        self.budget = DailyBudget(self.limits.daily_token_budget)
        self.inflight = InflightLimiter(self.limits.max_inflight)
        self.sessions = SessionStore(agent, int(os.getenv("SESSION_TTL_SECONDS", "1800")))
        self.metrics = Metrics()
        self.draining = False


def make_handler(app: App):
    class Handler(BaseHTTPRequestHandler):
        server_version = "agent"
        sys_version = ""

        def log_message(self, fmt, *args):  # keep logs quiet and structured; the audit log has the detail
            pass

        def _send(self, code: int, body: dict | str, headers: dict | None = None,
                  content_type: str = "application/json") -> None:
            data = (body if isinstance(body, str) else json.dumps(body)).encode()
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("X-Request-ID", self.request_id)
            self.send_header("Cache-Control", "no-store")
            for k, v in (headers or {}).items():
                self.send_header(k, str(v))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):  # noqa: N802
            self.request_id = self.headers.get("X-Request-ID") or uuid.uuid4().hex
            if self.path == "/healthz":
                return self._send(200, {"ok": True, "domain": app.agent.domain.name})
            if self.path == "/readyz":
                if app.draining:
                    return self._send(503, {"ready": False, "reason": "shutting down"})
                return self._send(200, {"ready": True})
            if self.path == "/metrics":
                return self._send(200, app.metrics.render(app.agent.domain.name, app.inflight.current, app.draining),
                                  content_type="text/plain; version=0.0.4")
            self._send(404, {"error": "not found"})

        def do_POST(self):  # noqa: N802
            self.request_id = self.headers.get("X-Request-ID") or uuid.uuid4().hex
            started = time.monotonic()
            if self.path != "/chat":
                return self._send(404, {"error": "not found"})
            if app.draining:
                app.metrics.observe(503, "draining", 0)
                return self._send(503, {"error": "shutting down, retry"}, {"Retry-After": 1})

            # 1. Who is calling? (401 bad token, 403 missing scope)
            try:
                principal = app.verifier.verify(self.headers.get("Authorization"))
            except AuthError as exc:
                app.metrics.observe(exc.status, "unauthorized", 0)
                return self._send(exc.status, {"error": str(exc)}, {"WWW-Authenticate": "Bearer"})

            # 2. How often? Per-user requests per minute, then the daily LLM token budget.
            limit_key = f"{principal.tenant}:{principal.user_id}"
            allowed, wait = app.bucket.take(limit_key)
            rl_headers = {"RateLimit-Policy": f'"per-user";q={app.limits.requests_per_minute};w=60'}
            if not allowed:
                app.metrics.observe(429, "rate_limited", 0)
                return self._send(429, {"error": "too many requests"},
                                  {**rl_headers, "Retry-After": max(1, round(wait))})
            if app.budget.remaining(limit_key) <= 0:
                app.metrics.observe(429, "budget_exhausted", 0)
                return self._send(429, {"error": "daily usage limit reached"}, {"Retry-After": 3600})

            # 3. Is the request well formed?
            length = int(self.headers.get("Content-Length", 0) or 0)
            if length <= 0 or length > MAX_BODY:
                app.metrics.observe(413, "bad_request", 0)
                return self._send(413, {"error": "body missing or too large"})
            try:
                body = json.loads(self.rfile.read(length))
                session_id, message = str(body["session_id"])[:128], str(body["message"])
            except (ValueError, KeyError, TypeError):
                app.metrics.observe(400, "bad_request", 0)
                return self._send(400, {"error": "send JSON with session_id and message"})

            # 4. Is this pod full? Shed load so the load balancer tries another pod.
            if not app.inflight.try_enter():
                app.metrics.observe(503, "overloaded", 0)
                return self._send(503, {"error": "busy, retry"}, {"Retry-After": 1})
            try:
                session = app.sessions.get(principal.user_id, session_id)
                result = app.agent.run(message, session)
            except Exception:  # never leak internals to the caller; the audit log has the trace
                app.metrics.observe(500, "error", time.monotonic() - started)
                return self._send(500, {"error": "internal error", "request_id": self.request_id})
            finally:
                app.inflight.leave()

            tokens = result.input_tokens + result.output_tokens
            app.budget.spend(limit_key, tokens)
            app.metrics.observe(200, result.status, time.monotonic() - started,
                                result.input_tokens, result.output_tokens)
            self._send(200, {**asdict(result), "request_id": self.request_id}, rl_headers)

    return Handler


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--domain", choices=NAMES, default=os.getenv("AGENT_DOMAIN"))
    p.add_argument("--mock", action="store_true", default=os.getenv("AGENT_MOCK", "").lower() in {"1", "true"})
    p.add_argument("--host", default=os.getenv("HOST", "127.0.0.1"), help="use 0.0.0.0 inside a container")
    p.add_argument("--port", type=int, default=int(os.getenv("PORT", "8080")))
    args = p.parse_args()
    if not args.domain:
        p.error("--domain or AGENT_DOMAIN is required")

    # No one is at a terminal to approve, so steps that need a human are declined (see the docstring).
    agent = build(args.domain, args.mock, "deny", os.getenv("AGENT_AUDIT_PATH", "audit.jsonl"))
    app = App(agent)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(app))
    server.daemon_threads = True

    def on_sigterm(signum, frame):
        # Kubernetes sends SIGTERM, then waits terminationGracePeriodSeconds before SIGKILL.
        app.draining = True  # /readyz now fails, so new traffic stops coming here

        def drain():
            deadline = time.time() + int(os.getenv("SHUTDOWN_GRACE_SECONDS", "20"))
            while app.inflight.current > 0 and time.time() < deadline:
                time.sleep(0.2)
            server.shutdown()
        threading.Thread(target=drain, daemon=True).start()

    signal.signal(signal.SIGTERM, on_sigterm)
    signal.signal(signal.SIGINT, on_sigterm)
    mode = "offline mock" if args.mock else "Claude API"
    print(json.dumps({"event": "start", "domain": args.domain, "model": mode, "host": args.host, "port": args.port,
                      "auth": app.verifier.s.mode}), flush=True)
    server.serve_forever()
    print(json.dumps({"event": "stopped"}), flush=True)


if __name__ == "__main__":
    main()
