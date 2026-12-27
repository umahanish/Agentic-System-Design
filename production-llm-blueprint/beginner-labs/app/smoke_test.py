"""smoke_test.py: prove that every part of the app can reach the parts it needs.

    python smoke_test.py                                   # Docker Compose on your laptop (lab 4)
    python smoke_test.py --ui http://localhost:3000 --api http://localhost:8080
    python smoke_test.py --ui http://localhost:3000 --api http://localhost:3000/api   # Kubernetes (lab 7)

It waits up to --wait seconds for the app to start, then checks, in order:
  1. the browser can load the UI
  2. the UI can reach the agent (nginx passes /api/ on)
  3. the agent can reach the database, the model and the MCP server (/health/deps)
  4. the agent -> MCP server path works for a real tool call
  5. the agent -> sandbox path works (runs a line of Python)
  6. a chat turn gets an answer from the model
  7. the turn was saved in the database (memory)
Standard library only. Exit code 0 means every check passed.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
import uuid

FIXES = {
    "database": "run `docker compose logs db`; check POSTGRES_PASSWORD in .env, then `docker compose up -d`",
    "model": "run `docker compose logs model`; the model image must contain coding-helper (lab 3, step 3)",
    "mcp": "run `docker compose logs mcp-tools`; the agent expects it at http://mcp-tools:8000/mcp",
}
results: list[bool] = []


def call(url: str, body: dict | None = None, timeout: float = 30) -> tuple[int, str]:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"} if data else {})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # noqa: S310 - URLs from the command line
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode("utf-8", "replace")
    except OSError as err:
        return 0, str(err)


def check(ok: bool, what: str, fix: str = "") -> bool:
    results.append(ok)
    print(f"{'PASS' if ok else 'FAIL'}  {what}" + ("" if ok or not fix else f"\n      Fix: {fix}"), flush=True)
    return ok


def wait_for(url: str, seconds: float) -> bool:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        status, _ = call(url, timeout=5)
        if status == 200:
            return True
        time.sleep(3)
    return False


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check that the app's parts can reach each other.")
    parser.add_argument("--ui", default="http://localhost:3000")
    parser.add_argument("--api", default="http://localhost:8080")
    parser.add_argument("--wait", type=float, default=180, help="seconds to wait for the app to start")
    args = parser.parse_args(argv)
    api, ui = args.api.rstrip("/"), args.ui.rstrip("/")

    print(f"Waiting up to {args.wait:.0f}s for {api}/health ...")
    if not check(wait_for(api + "/health", args.wait), f"agent API answers at {api}/health",
                 "run `docker compose ps`; every service should say healthy. Then `docker compose logs agent`."):
        return 1

    status, page = call(ui + "/")
    check(status == 200 and "Coding agent" in page, f"1. UI page loads at {ui}",
          "run `docker compose logs ui`")
    status, _ = call(ui + "/api/health")
    check(status == 200, "2. UI reaches the agent through nginx (/api/health)",
          "check ui/nginx.conf: proxy_pass must point at http://agent:8080/")

    status, text = call(api + "/health/deps", timeout=60)
    try:
        deps = json.loads(text)
    except ValueError:
        deps = {}
    for name in ("database", "model", "mcp"):
        dep = deps.get(name, {"ok": False, "detail": f"no answer (HTTP {status})"})
        check(dep["ok"], f"3. agent -> {name}: {dep['detail']}", FIXES[name])

    session = "smoke-" + uuid.uuid4().hex[:8]
    status, text = call(api + "/chat", {"session_id": session, "message": '/tool word_count {"text": "one two three"}'})
    check(status == 200 and json.loads(text).get("reply", "").strip() == "3",
          "4. agent -> MCP server: word_count tool answered 3", f"got HTTP {status}: {text[:200]}")
    status, text = call(api + "/chat", {"session_id": session, "message": "/run print(6 * 7)"})
    try:
        stdout = json.loads(json.loads(text)["reply"]).get("stdout", "")
    except (ValueError, KeyError, AttributeError):
        stdout = ""
    check(status == 200 and stdout.strip() == "42", "5. agent -> sandbox: Python printed 42",
          f"got HTTP {status}: {text[:200]}")

    print("Asking the model a question (a laptop model can take a minute the first time) ...", flush=True)
    status, text = call(api + "/chat", {"session_id": session, "message": "In one short sentence, what is a Python list?"},
                        timeout=300)
    reply = json.loads(text).get("reply", "") if status == 200 else ""
    check(status == 200 and len(reply) > 0, f"6. agent -> model: answered {reply[:80]!r}",
          f"got HTTP {status}: {text[:200]}. Run `docker compose logs model agent`.")

    status, text = call(api + f"/history?session_id={session}")
    saved = json.loads(text).get("messages", []) if status == 200 else []
    check(len(saved) >= 6, f"7. agent -> database: {len(saved)} messages saved for this conversation",
          "the agent could not write to the database; run `docker compose logs agent db`")

    failed = results.count(False)
    print(f"\n{len(results) - failed} of {len(results)} checks passed." +
          (" Every part can reach the parts it needs." if not failed else " Read the Fix lines above."))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
