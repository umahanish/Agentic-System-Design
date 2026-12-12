"""A tiny HTTP API around one domain agent, using only the Python standard library.

    python server.py --domain banking --mock            # http://localhost:8080
    curl -s localhost:8080/chat -d '{"session_id": "s1", "message": "What is my balance?"}'

This is a teaching server, not a production one. What production adds (see
00-reference-architecture/scale-1m.md): an API gateway with auth and rate limits,
many stateless workers behind a load balancer, sessions in Redis instead of a
dict, a real approval queue (a step that needs a human returns "pending" and
resumes later, instead of being declined as it is here), and traces shipped to
an observability backend instead of a local file.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from domains import NAMES
from run import build

MAX_BODY = 16_000


def make_handler(agent):
    sessions = {}

    class Handler(BaseHTTPRequestHandler):
        def _send(self, code: int, body: dict) -> None:
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):  # noqa: N802
            if self.path == "/healthz":
                return self._send(200, {"ok": True, "domain": agent.domain.name})
            self._send(404, {"error": "not found"})

        def do_POST(self):  # noqa: N802
            if self.path != "/chat":
                return self._send(404, {"error": "not found"})
            length = int(self.headers.get("Content-Length", 0))
            if length <= 0 or length > MAX_BODY:
                return self._send(413, {"error": "body missing or too large"})
            try:
                body = json.loads(self.rfile.read(length))
                session_id, message = str(body["session_id"]), str(body["message"])
            except (ValueError, KeyError):
                return self._send(400, {"error": "send JSON with session_id and message"})
            session = sessions.setdefault(session_id, agent.new_session())
            result = agent.run(message, session)
            self._send(200, asdict(result))

    return Handler


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--domain", choices=NAMES, required=True)
    p.add_argument("--mock", action="store_true")
    p.add_argument("--port", type=int, default=8080)
    args = p.parse_args()
    # No one is at a terminal to approve, so steps that need a human are declined (see the docstring).
    agent = build(args.domain, args.mock, "deny", "audit.jsonl")
    print(f"{agent.domain.title} on http://localhost:{args.port}  (POST /chat, GET /healthz)")
    ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(agent)).serve_forever()


if __name__ == "__main__":
    main()
