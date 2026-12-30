"""A small MCP server over Streamable HTTP, written with the Python standard library only.

Why not the official SDK? It is the right choice for a production server, and the tests
use the official Python SDK as a client to prove this one speaks the same protocol.
Here the goal is teaching: every part of the protocol is visible in about 300 lines,
and the hub runs on a locked-down laptop where nothing can be installed.

What it implements (MCP revisions 2025-03-26, 2025-06-18 and 2025-11-25):

* One endpoint, ``POST /mcp``, that takes one JSON-RPC message and answers with JSON.
  Notifications get ``202 Accepted`` with no body.
* ``initialize``, ``ping``, ``tools/list``, ``tools/call``, ``resources/list``,
  ``resources/read`` and ``resources/templates/list``.
* Stateless: no ``Mcp-Session-Id`` is needed, so any request can go to any copy of the
  server. That is what lets a platform team run several copies behind a load balancer.
* ``GET`` and ``DELETE`` on ``/mcp`` return 405: this server never pushes messages.
* An ``Origin`` check against DNS rebinding, as the specification asks of local servers.
* ``server/discover`` (the newer stateless handshake) answers "method not found", so a
  newer client falls back to ``initialize``.
"""
from __future__ import annotations

import json
import re
import signal
import sys
import threading
import time
import traceback
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable
from urllib.parse import urlsplit

from .process import supervisor_gone

SUPPORTED_VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26")
LATEST_VERSION = SUPPORTED_VERSIONS[0]
MAX_BODY_BYTES = 1_000_000
SCOPE_META_KEY = "localhub/requiredScope"   # put on each tool so the gateway can enforce it

# JSON-RPC error codes
PARSE_ERROR, INVALID_REQUEST, METHOD_NOT_FOUND, INVALID_PARAMS, INTERNAL_ERROR = (
    -32700, -32600, -32601, -32602, -32603)
RESOURCE_NOT_FOUND = -32002
TOOL_NAME_RE = re.compile(r"^[a-zA-Z0-9_-]{1,64}$")   # also the rule Claude applies to tool names
LOCAL_ORIGIN_HOSTS = {"localhost", "127.0.0.1", "[::1]", "::1"}


class ToolError(Exception):
    """Raise inside a tool to return a readable error to the model (isError: true)."""


class RpcError(Exception):
    def __init__(self, code: int, message: str, data: Any = None):
        super().__init__(message)
        self.code, self.message, self.data = code, message, data

    def to_dict(self) -> dict:
        error = {"code": self.code, "message": self.message}
        if self.data is not None:
            error["data"] = self.data
        return error


def rpc_result(msg_id, result) -> dict:
    return {"jsonrpc": "2.0", "id": msg_id, "result": result}


def rpc_error(msg_id, code: int, message: str, data: Any = None) -> dict:
    return {"jsonrpc": "2.0", "id": msg_id, "error": RpcError(code, message, data).to_dict()}


def origin_allowed(origin: str | None) -> bool:
    """Browsers send Origin. A page on the internet must not reach a server on your laptop."""
    if not origin:
        return True   # not a browser (curl, Python, Claude Code)
    host = urlsplit(origin).hostname or ""
    return host in LOCAL_ORIGIN_HOSTS or f"[{host}]" in LOCAL_ORIGIN_HOSTS


@dataclass
class Tool:
    name: str
    description: str
    input_schema: dict
    handler: Callable[..., Any]
    scope: str
    read_only: bool = True
    title: str = ""

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "title": self.title or self.name.replace("_", " ").capitalize(),
            "description": self.description,
            "inputSchema": self.input_schema,
            "annotations": {"readOnlyHint": self.read_only, "destructiveHint": False,
                            "idempotentHint": self.read_only, "openWorldHint": False},
            "_meta": {SCOPE_META_KEY: self.scope},
        }


@dataclass
class Resource:
    uri: str
    name: str
    description: str
    mime_type: str
    reader: Callable[[], str]

    def to_dict(self) -> dict:
        return {"uri": self.uri, "name": self.name, "description": self.description,
                "mimeType": self.mime_type}


@dataclass
class CallContext:
    """Passed to tools that ask for it: who called, and the request id for the audit trail."""
    client: str
    scopes: frozenset
    request_id: str = ""


def _check_type(value, schema: dict, path: str) -> None:
    kind = schema.get("type")
    checks = {"string": str, "boolean": bool, "object": dict, "array": list}
    if kind == "integer":
        ok = isinstance(value, int) and not isinstance(value, bool)
    elif kind == "number":
        ok = isinstance(value, (int, float)) and not isinstance(value, bool)
    elif kind in checks:
        ok = isinstance(value, checks[kind])
    else:
        ok = True
    if not ok:
        raise RpcError(INVALID_PARAMS, f"{path} must be of type {kind}")
    if "enum" in schema and value not in schema["enum"]:
        raise RpcError(INVALID_PARAMS, f"{path} must be one of {schema['enum']}")
    if kind == "integer" or kind == "number":
        if "minimum" in schema and value < schema["minimum"]:
            raise RpcError(INVALID_PARAMS, f"{path} must be >= {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            raise RpcError(INVALID_PARAMS, f"{path} must be <= {schema['maximum']}")
    if kind == "string" and "maxLength" in schema and len(value) > schema["maxLength"]:
        raise RpcError(INVALID_PARAMS, f"{path} is longer than {schema['maxLength']} characters")
    if kind == "array" and "items" in schema:
        for i, item in enumerate(value):
            _check_type(item, schema["items"], f"{path}[{i}]")


def validate_arguments(schema: dict, arguments: dict) -> dict:
    """Enough JSON Schema for flat tool inputs: required, types, enum, min/max, no extra fields."""
    if not isinstance(arguments, dict):
        raise RpcError(INVALID_PARAMS, "arguments must be an object")
    props = schema.get("properties", {})
    missing = [name for name in schema.get("required", []) if name not in arguments]
    if missing:
        raise RpcError(INVALID_PARAMS, f"missing required argument(s): {', '.join(missing)}")
    extra = [name for name in arguments if name not in props]
    if extra and schema.get("additionalProperties") is False:
        raise RpcError(INVALID_PARAMS, f"unknown argument(s): {', '.join(extra)}")
    clean = {}
    for name, prop in props.items():
        if name in arguments:
            _check_type(arguments[name], prop, name)
            clean[name] = arguments[name]
        elif "default" in prop:
            clean[name] = prop["default"]
    return clean


class MCPServer:
    """Register tools and resources with decorators, then call ``serve()``."""

    def __init__(self, name: str, version: str, title: str = "", instructions: str = ""):
        self.name, self.version, self.title, self.instructions = name, version, title or name, instructions
        self.tools: dict[str, Tool] = {}
        self.resources: dict[str, Resource] = {}
        self.resource_lister: Callable[[], list[Resource]] | None = None

    # ------------------------------------------------------------ registration
    def tool(self, *, description: str, params: dict | None = None, required: list | None = None,
             read_only: bool = True, scope: str | None = None, title: str = "", name: str | None = None,
             wants_context: bool = False):
        """Decorator. ``params`` maps argument name to a JSON Schema fragment."""
        def register(fn):
            tool_name = name or fn.__name__
            if not TOOL_NAME_RE.match(tool_name):
                raise ValueError(f"tool name {tool_name!r} must match {TOOL_NAME_RE.pattern}")
            schema = {"type": "object", "properties": params or {}, "required": required or [],
                      "additionalProperties": False}
            needed = scope or f"{self.name}:{'read' if read_only else 'write'}"
            handler = fn if wants_context else (lambda _ctx, **kw: fn(**kw))
            self.tools[tool_name] = Tool(tool_name, description, schema, handler, needed, read_only, title)
            return fn
        return register

    def list_resources(self, fn: Callable[[], list[Resource]]):
        """Decorator for a function that returns the current resources (they can change on disk)."""
        self.resource_lister = fn
        return fn

    def _resources(self) -> dict[str, Resource]:
        found = dict(self.resources)
        if self.resource_lister:
            found.update({r.uri: r for r in self.resource_lister()})
        return found

    # ------------------------------------------------------------ JSON-RPC
    def handle(self, message: Any, ctx: CallContext) -> dict | None:
        """Answer one JSON-RPC message. Returns None for notifications and responses."""
        if isinstance(message, list):
            return rpc_error(None, INVALID_REQUEST, "JSON-RPC batches are not supported (removed in MCP 2025-06-18)")
        if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
            return rpc_error(None, INVALID_REQUEST, "not a JSON-RPC 2.0 message")
        if "method" not in message:
            return None   # a response to something we never asked: ignore
        msg_id = message.get("id")
        if msg_id is None:
            return None   # notification, such as notifications/initialized
        method, params = message["method"], message.get("params") or {}
        try:
            return rpc_result(msg_id, self.dispatch(method, params, ctx))
        except RpcError as exc:
            return {"jsonrpc": "2.0", "id": msg_id, "error": exc.to_dict()}
        except Exception:   # never leak a stack trace to the caller
            traceback.print_exc(file=sys.stderr)
            return rpc_error(msg_id, INTERNAL_ERROR, "internal server error")

    def dispatch(self, method: str, params: dict, ctx: CallContext):
        if method == "initialize":
            asked = params.get("protocolVersion")
            return {
                "protocolVersion": asked if asked in SUPPORTED_VERSIONS else LATEST_VERSION,
                "capabilities": self.capabilities(),
                "serverInfo": {"name": self.name, "title": self.title, "version": self.version},
                "instructions": self.instructions,
            }
        if method == "ping":
            return {}
        if method == "tools/list":
            return {"tools": [t.to_dict() for t in self.tools.values()]}
        if method == "tools/call":
            return self.call_tool(params, ctx)
        if method.startswith("resources/") and f"{self.name}:read" not in ctx.scopes:
            raise RpcError(INVALID_REQUEST, f"access denied: resources need scope {self.name}:read")
        if method == "resources/list":
            return {"resources": [r.to_dict() for r in self._resources().values()]}
        if method == "resources/templates/list":
            return {"resourceTemplates": []}
        if method == "resources/read":
            uri = params.get("uri")
            resource = self._resources().get(uri)
            if resource is None:
                raise RpcError(RESOURCE_NOT_FOUND, f"resource not found: {uri}")
            return {"contents": [{"uri": uri, "mimeType": resource.mime_type, "text": resource.reader()}]}
        raise RpcError(METHOD_NOT_FOUND, f"method not found: {method}")

    def capabilities(self) -> dict:
        caps = {"tools": {"listChanged": False}}
        if self.resources or self.resource_lister:
            caps["resources"] = {"listChanged": False, "subscribe": False}
        return caps

    def call_tool(self, params: dict, ctx: CallContext) -> dict:
        tool = self.tools.get(params.get("name"))
        if tool is None:
            raise RpcError(INVALID_PARAMS, f"unknown tool: {params.get('name')}")
        if tool.scope not in ctx.scopes:
            # The gateway checks this first. Checking again here is defence in depth.
            return tool_error(f"access denied: {tool.name} needs scope {tool.scope}")
        arguments = validate_arguments(tool.input_schema, params.get("arguments") or {})
        try:
            data = tool.handler(ctx, **arguments)
        except ToolError as exc:
            return tool_error(str(exc))
        return tool_result(data)


def tool_result(data) -> dict:
    structured = data if isinstance(data, dict) else {"result": data}
    return {"content": [{"type": "text", "text": json.dumps(structured, indent=2, ensure_ascii=False)}],
            "structuredContent": structured, "isError": False}


def tool_error(text: str) -> dict:
    return {"content": [{"type": "text", "text": text}], "isError": True}


# ------------------------------------------------------------ HTTP transport

def read_json_body(handler: BaseHTTPRequestHandler):
    length = int(handler.headers.get("Content-Length") or 0)
    if length > MAX_BODY_BYTES:
        raise RpcError(INVALID_REQUEST, "request body too large")
    raw = handler.rfile.read(length) if length else b""
    try:
        return json.loads(raw or b"null")
    except json.JSONDecodeError as exc:
        raise RpcError(PARSE_ERROR, f"invalid JSON: {exc.msg}") from exc


def json_bytes(payload) -> bytes:
    """JSON with <, > and & written as \\u escapes: the same data, but never readable as HTML."""
    text = json.dumps(payload, ensure_ascii=False)
    return text.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e").encode("utf-8")


class JsonHandler(BaseHTTPRequestHandler):
    """Shared helpers for the servers and the gateway."""
    server_version = "local-mcp-hub/1.0"
    protocol_version = "HTTP/1.1"
    quiet = True

    def send_json(self, status: int, payload, headers: dict | None = None) -> None:
        body = json_bytes(payload)
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        # A browser must never treat a reply as a web page, even one that echoes input.
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        # Reviewed, not XSS: the body is application/json with nosniff and CSP, and json_bytes()
        # escapes < > & (test_replies_cannot_be_read_as_html). Marked safe by the repo owner.
        self.wfile.write(body)  # NOSONAR

    def send_empty(self, status: int, headers: dict | None = None) -> None:
        self.send_response(status)
        self.send_header("Content-Length", "0")
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.end_headers()

    def drain_body(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        if 0 < length <= MAX_BODY_BYTES:
            self.rfile.read(length)

    def log_message(self, fmt, *args):   # one short line per request on stderr, or nothing
        if not self.quiet:
            sys.stderr.write(f"{time.strftime('%H:%M:%S')} {self.address_string()} {fmt % args}\n")

    def protocol_header_ok(self) -> bool:
        version = self.headers.get("MCP-Protocol-Version")
        return version is None or version in SUPPORTED_VERSIONS


def make_backend_handler(server: MCPServer, authenticate: Callable[[Any], CallContext]):
    """HTTP handler for one MCP server. ``authenticate`` checks the gateway's assertion."""

    class Handler(JsonHandler):
        def do_GET(self):
            if self.path == "/healthz":
                self.send_json(200, {"status": "ok", "server": server.name, "version": server.version})
            elif self.path.split("?")[0] == "/mcp":
                self.send_empty(405, {"Allow": "POST"})
            else:
                self.send_json(404, {"error": "not found"})

        def do_DELETE(self):
            self.send_empty(405, {"Allow": "POST"})

        def do_POST(self):
            if self.path.split("?")[0] != "/mcp":
                self.drain_body()
                return self.send_json(404, {"error": "not found"})
            if not origin_allowed(self.headers.get("Origin")):
                self.drain_body()
                return self.send_json(403, {"error": "origin not allowed"})
            if not self.protocol_header_ok():
                self.drain_body()
                return self.send_json(400, rpc_error(None, INVALID_REQUEST, "unsupported MCP-Protocol-Version"))
            try:
                ctx = authenticate(self.headers)
            except Exception as exc:   # AuthError and anything odd in the header
                self.drain_body()
                return self.send_json(401, {"error": f"unauthorized: {exc}. Call this server through the gateway."})
            try:
                message = read_json_body(self)
            except RpcError as exc:
                return self.send_json(400, {"jsonrpc": "2.0", "id": None, "error": exc.to_dict()})
            reply = server.handle(message, ctx)
            if reply is None:
                return self.send_empty(202)
            self.send_json(200, reply)

    return Handler


def run_http(httpd: ThreadingHTTPServer, label: str) -> None:
    """Serve until Ctrl+C, SIGTERM or (on Windows) Ctrl+Break, then shut down cleanly."""
    stop = threading.Event()

    def on_signal(*_):
        stop.set()

    for sig_name in ("SIGINT", "SIGTERM", "SIGBREAK"):
        if hasattr(signal, sig_name):
            try:
                signal.signal(getattr(signal, sig_name), on_signal)
            except (ValueError, OSError):
                pass
    thread = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.25}, daemon=True)
    thread.start()
    host, port = httpd.server_address[:2]
    print(f"{label} listening on {host}:{port}", flush=True)
    try:
        while not stop.is_set():
            if supervisor_gone():
                print(f"{label}: the supervisor has gone, stopping", flush=True)
                break
            stop.wait(0.5)
    except KeyboardInterrupt:
        stop.set()
    httpd.shutdown()
    httpd.server_close()
    print(f"{label} stopped", flush=True)
