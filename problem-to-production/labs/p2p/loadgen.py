"""A small closed-loop load generator for OpenAI-compatible servers. Standard library only.

    python3 -m p2p.loadgen --base-url http://127.0.0.1:8000 --users 1 4 16 --seconds 5

Each "user" is a thread that sends a request, waits for the answer, and sends the next. Each step
runs a fixed number of users for a fixed time. For real tests use Locust or k6; this one exists so
you can see every line of what a load test does.
"""

from __future__ import annotations

import argparse
import sys
import threading
import time

from p2p import lab
from p2p.httpjson import http_json

PROMPTS = ("What is my balance?", "Transfer 50 to Sam", "Order a cheque book", "My card was stolen",
           "Show my last five transactions")


def one(base_url: str, model: str, prompt: str, token: str) -> dict:
    l4 = lab.get("lab04")
    started = time.perf_counter()
    try:
        status, body = http_json(f"{base_url}/v1/chat/completions",
                                 l4.chat_request(model, "Be brief.", prompt, 64), timeout=30, token=token)
    except OSError:
        status, body = 0, None
    ms = (time.perf_counter() - started) * 1000
    # This API call is not streamed, so time to first token is not visible here; we use the whole
    # latency as a safe upper bound. Stream (stream=true) to measure TTFT for real.
    return {"ok": status == 200, "status": status, "latency_ms": ms, "ttft_ms": ms}


def step(base_url: str, model: str, users: int, seconds: float, token: str = "") -> tuple[list[dict], float]:
    results: list[dict] = []
    lock = threading.Lock()
    stop = time.perf_counter() + seconds

    def user(i: int):
        n = 0
        while time.perf_counter() < stop:
            r = one(base_url, model, PROMPTS[(i + n) % len(PROMPTS)], token)
            with lock:
                results.append(r)
            n += 1

    started = time.perf_counter()
    threads = [threading.Thread(target=user, args=(i,)) for i in range(users)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results, time.perf_counter() - started


def run(base_url: str, model: str, users_steps: list[int], seconds: float, slo: dict, token: str = "") -> list[dict]:
    l6 = lab.get("lab06")
    summaries = []
    for users in users_steps:
        results, duration = step(base_url, model, users, seconds, token)
        s = l6.summarise(results, duration)
        s["users"] = users
        s["breaches"] = l6.slo_breaches(s, slo)
        summaries.append(s)
    return summaries


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Step load test against an OpenAI-compatible server.")
    p.add_argument("--base-url", default="http://127.0.0.1:8000")
    p.add_argument("--model", default="bank-selfhosted")
    p.add_argument("--users", type=int, nargs="+", default=[1, 4, 16])
    p.add_argument("--seconds", type=float, default=5)
    p.add_argument("--p95-ms", type=float, default=2000)
    p.add_argument("--error-rate", type=float, default=0.01)
    p.add_argument("--token", default="")
    p.add_argument("--mine", action="store_true", help="use your exercises/lab06.py")
    a = p.parse_args(argv)
    lab.use("exercises" if a.mine else "solutions")
    slo = {"p95_ms": a.p95_ms, "error_rate": a.error_rate}
    rows = run(a.base_url.rstrip("/"), a.model, a.users, a.seconds, slo, a.token)
    print(f"{'users':>5} {'rps':>7} {'p50 ms':>8} {'p95 ms':>8} {'p99 ms':>8} {'errors':>7}  SLO")
    for r in rows:
        print(f"{r['users']:>5} {r['rps']:>7.1f} {r['p50_ms']:>8.0f} {r['p95_ms']:>8.0f} {r['p99_ms']:>8.0f} "
              f"{r['error_rate']:>7.1%}  {'ok' if not r['breaches'] else '; '.join(r['breaches'])}")
    best = lab.get("lab06").max_rps_within_slo(rows, slo)
    print(f"\nHighest load that met the SLO: {best:.1f} requests per second.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
