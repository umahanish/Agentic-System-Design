"""channels/web.py: the agent as a small web API. The UI (lab 3) calls it; so does smoke_test.py.

    GET  /health          is the process up?            {"status": "ok"}
    GET  /health/deps     can it reach the database, the model and the MCP server?  (503 if not)
    POST /chat            {"session_id": "s1", "message": "hi"}  ->  {"reply": "...", ...}
    GET  /history?session_id=s1                         the conversation as saved in memory

Run it (from coding-agent/):  python -m channels.web       then open http://localhost:8080/health
Standard library only, so you can read all of it.
"""

from __future__ import annotations

import json
import os
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from agent import Agent
from middleware.limits import LimitReached

MAX_BODY = 16_000
AGENT = None
TURN_LOCK = threading.Lock()  # one turn at a time: a laptop model answers one question at a time anyway


def html_safe_json(body: dict) -> str:
    """JSON with <, > and & written as \\u escapes: still the same JSON, but never readable as HTML."""
    text = json.dumps(body)
    return text.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")


def get_agent() -> Agent:
    global AGENT
    if AGENT is None:
        AGENT = Agent()
    return AGENT


class Handler(BaseHTTPRequestHandler):
    server_version = "coding-agent"

    def _send(self, status: int, body: dict) -> None:
        data = html_safe_json(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        # Safe to echo: the body is JSON with <, > and & escaped, sent as application/json with nosniff.
        self.wfile.write(data)  # NOSONAR

    def do_GET(self) -> None:  # noqa: N802
        url = urllib.parse.urlparse(self.path)
        if url.path == "/health":
            self._send(200, {"status": "ok"})
        elif url.path == "/health/deps":
            deps = get_agent().check_dependencies()
            self._send(200 if all(d["ok"] for d in deps.values()) else 503, deps)
        elif url.path == "/history":
            session = urllib.parse.parse_qs(url.query).get("session_id", ["default"])[0][:100]
            self._send(200, {"session_id": session, "messages": get_agent().memory.history(session, 50)})
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/chat":
            self._send(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length <= 0 or length > MAX_BODY:
            self._send(413 if length > MAX_BODY else 400, {"error": f"send a JSON body under {MAX_BODY} bytes"})
            return
        try:
            body = json.loads(self.rfile.read(length))
            session, message = str(body.get("session_id") or "default")[:100], str(body["message"])
        except (ValueError, KeyError, AttributeError):
            self._send(400, {"error": 'send JSON like {"session_id": "s1", "message": "hello"}'})
            return
        try:
            with TURN_LOCK:
                self._send(200, get_agent().run(session, message))
        except LimitReached as err:
            self._send(400, {"error": str(err)})
        except OSError as err:  # the model or the database did not answer
            self._send(502, {"error": f"a dependency did not answer: {err}. Check GET /health/deps."})

    def log_message(self, fmt: str, *args) -> None:  # quieter: health checks every few seconds
        if "/health" not in (args[0] if args else ""):
            super().log_message(fmt, *args)


def main() -> None:
    port = int(os.getenv("PORT", "8080"))
    # Inside a container the server must listen on all interfaces; Docker and Kubernetes decide who reaches it.
    host = os.getenv("HOST", "0.0.0.0")  # noqa: S104
    # Plain HTTP inside the cluster; HTTPS ends at the gateway in front of it (blueprint step 06).
    print(f"coding-agent listening on {host}:{port}  (model: {get_agent().model.name})", flush=True)
    ThreadingHTTPServer((host, port), Handler).serve_forever()  # NOSONAR


if __name__ == "__main__":
    main()
