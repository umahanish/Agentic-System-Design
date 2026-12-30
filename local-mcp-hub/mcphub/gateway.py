"""The hub gateway: the one front door that apps and AI clients call.

It does what an API gateway or MCP gateway does on a shared company platform:

* Sign-in. ``POST /oauth/token`` swaps an app's client id and secret for a 15-minute
  token. AI clients that can only send a fixed header use an API key instead.
* Discovery. ``GET /registry`` lists the servers, their health, their endpoints and the
  tools this caller may use.
* Routing. ``POST /mcp/<server>`` reaches one server. ``POST /mcp`` is one combined
  endpoint with every tool you may use, named ``<server>__<tool>``; handy for clients
  that take a single MCP URL.
* Least privilege. Every tool needs a scope. Tools you lack are hidden from tools/list,
  and a call to one is refused.
* Rate limits per client, a request id on every call, and an audit log
  (``<hub home>/logs/audit.jsonl``) that records who called what, but never the
  argument values.
* No token passthrough. The caller's token stops here. The server gets a 60-second
  assertion signed with a separate key, so nothing can reach a server without the gateway.
"""
from __future__ import annotations

import base64
import json
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from http.server import ThreadingHTTPServer
from pathlib import Path

from .auth import (API_KEY_PREFIX, GATEWAY_AUDIENCE, AuthError, Identity, KeyStore, issue_access_token,
                   issue_assertion, jwt_decode, scope_list)
from .config import HubConfig
from .protocol import (INVALID_REQUEST, LATEST_VERSION, METHOD_NOT_FOUND, PARSE_ERROR, SCOPE_META_KEY,
                       SUPPORTED_VERSIONS, JsonHandler, RpcError, origin_allowed, rpc_error, rpc_result,
                       run_http, tool_error)
from . import __version__

SEPARATOR = "__"            # combined endpoint tool names: <server>__<tool>
NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # never send localhost calls via a proxy


class RateLimiter:
    """A token bucket per client: up to N calls a minute, refilled smoothly."""

    def __init__(self):
        self.buckets: dict[str, list[float]] = {}
        self.lock = threading.Lock()

    def allow(self, key: str, per_minute: int) -> float:
        """Return 0 if allowed, else the seconds to wait."""
        if per_minute <= 0:
            return 0.0
        now = time.monotonic()
        with self.lock:
            tokens, last = self.buckets.get(key, [float(per_minute), now])
            tokens = min(float(per_minute), tokens + (now - last) * per_minute / 60.0)
            if tokens >= 1.0:
                self.buckets[key] = [tokens - 1.0, now]
                return 0.0
            self.buckets[key] = [tokens, now]
            return (1.0 - tokens) * 60.0 / per_minute


class AuditLog:
    def __init__(self, path: Path, max_bytes: int = 5_000_000):
        self.path, self.max_bytes, self.lock = path, max_bytes, threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, **event) -> None:
        event = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"), **event}
        line = json.dumps(event, ensure_ascii=False) + "\n"
        with self.lock:
            if self.path.exists() and self.path.stat().st_size > self.max_bytes:
                self.path.replace(self.path.with_suffix(".jsonl.1"))
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(line)


class Catalog:
    """What each server offers and whether it is up. Refreshed in the background."""

    def __init__(self, cfg: HubConfig, store: KeyStore):
        self.cfg, self.store = cfg, store
        self.tools: dict[str, dict[str, dict]] = {name: {} for name in cfg.servers}
        self.info: dict[str, dict] = {name: {} for name in cfg.servers}
        self.status: dict[str, dict] = {name: {"status": "unknown"} for name in cfg.servers}
        self.lock = threading.Lock()

    def backend_rpc(self, server: str, method: str, params: dict | None = None) -> dict:
        identity = Identity("gateway", frozenset({f"{server}:read"}), "assertion")
        body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
        status, _, data = forward(self.cfg, self.store, server, body, identity, uuid.uuid4().hex[:16])
        if status != 200:
            raise RuntimeError(f"HTTP {status}")
        reply = json.loads(data)
        if "error" in reply:
            raise RuntimeError(reply["error"].get("message", "error"))
        return reply["result"]

    def refresh(self, only: str | None = None) -> None:
        for name in ([only] if only else list(self.cfg.servers)):
            try:
                init = self.backend_rpc(name, "initialize", {"protocolVersion": LATEST_VERSION, "capabilities": {},
                                                             "clientInfo": {"name": "hub-gateway", "version": __version__}})
                tools = self.backend_rpc(name, "tools/list")["tools"]
                with self.lock:
                    self.info[name] = init
                    self.tools[name] = {t["name"]: t for t in tools}
                    self.status[name] = {"status": "up", "checked_at": time.strftime("%H:%M:%S"),
                                         "tools": len(tools)}
            except Exception as exc:   # down, starting, or broken: keep the last known tools
                with self.lock:
                    self.status[name] = {"status": "down", "checked_at": time.strftime("%H:%M:%S"),
                                         "error": str(exc)[:200]}

    def start(self) -> None:
        def loop():
            while True:
                self.refresh()
                time.sleep(self.cfg.catalog_refresh_seconds)
        threading.Thread(target=loop, daemon=True, name="catalog").start()

    def tool(self, server: str, name: str) -> dict | None:
        found = self.tools.get(server, {}).get(name)
        if found is None:
            self.refresh(server)   # a server may have just started or added a tool
            found = self.tools.get(server, {}).get(name)
        return found

    def has_resources(self, server: str) -> bool:
        return "resources" in (self.info.get(server, {}).get("capabilities") or {})


def required_scope(tool: dict, server: str) -> str:
    return (tool.get("_meta") or {}).get(SCOPE_META_KEY) or f"{server}:write"   # unknown: assume the strongest


def visible(tool: dict, server: str, identity: Identity) -> bool:
    return identity.has(required_scope(tool, server))


def forward(cfg: HubConfig, store: KeyStore, server: str, body: bytes, identity: Identity, request_id: str,
            headers: dict | None = None):
    """POST one JSON-RPC message to a server, with the gateway's assertion instead of the caller's token."""
    out = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
           "X-Hub-Assertion": issue_assertion(store.internal_key, identity, server, request_id),
           "X-Request-Id": request_id}
    for name in ("MCP-Protocol-Version", "Mcp-Session-Id"):
        if headers and headers.get(name):
            out[name] = headers[name]
    req = urllib.request.Request(cfg.server_url(server) + "/mcp", data=body, method="POST", headers=out)
    try:
        with NO_PROXY.open(req, timeout=cfg.backend_timeout_seconds) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()
    except (urllib.error.URLError, OSError) as exc:
        return 502, {}, json.dumps({"error": f"server '{server}' is not reachable: {exc}"}).encode()


class Gateway:
    def __init__(self, cfg: HubConfig):
        self.cfg = cfg
        self.store = KeyStore.load(cfg.home)
        self.catalog = Catalog(cfg, self.store)
        self.limiter = RateLimiter()
        self.audit = AuditLog(cfg.home / "logs" / "audit.jsonl")
        self.keys_mtime = self.store.path.stat().st_mtime

    # ------------------------------------------------------------ sign-in
    def reload_keys_if_changed(self) -> None:
        """'hub.py rotate' rewrites keys.json; pick the change up without a restart."""
        try:
            mtime = self.store.path.stat().st_mtime
        except OSError:
            return
        if mtime != self.keys_mtime:
            self.store = self.catalog.store = KeyStore.load(self.cfg.home)
            self.keys_mtime = mtime

    def authenticate(self, headers) -> Identity:
        self.reload_keys_if_changed()
        value = headers.get("Authorization", "")
        scheme, _, token = value.partition(" ")
        if scheme.lower() != "bearer" or not token:
            raise AuthError("send Authorization: Bearer <token or API key>")
        token = token.strip()
        if token.startswith(API_KEY_PREFIX):
            client = self.store.client_for_api_key(token)
            cc = self.cfg.clients.get(client or "")
            if cc is None or cc.type != "api_key":
                raise AuthError("unknown API key")
            return Identity(client, frozenset(cc.scopes), "api_key")
        claims = jwt_decode(token, self.store.signing_key, audience=GATEWAY_AUDIENCE)
        cc = self.cfg.clients.get(claims["sub"])
        if cc is None:
            raise AuthError("client no longer exists")
        # A scope taken out of hub.toml stops working at once, even in tokens already issued.
        return Identity(claims["sub"], frozenset(scope_list(claims.get("scope"))) & frozenset(cc.scopes), "token")

    def token_response(self, form: dict, headers) -> tuple[int, dict]:
        basic = headers.get("Authorization", "")
        if basic.lower().startswith("basic "):
            try:
                cid, _, secret = base64.b64decode(basic[6:]).decode("utf-8").partition(":")
                form.setdefault("client_id", urllib.parse.unquote(cid))
                form.setdefault("client_secret", urllib.parse.unquote(secret))
            except (ValueError, UnicodeDecodeError):
                pass
        if form.get("grant_type") != "client_credentials":
            return 400, {"error": "unsupported_grant_type", "error_description": "use grant_type=client_credentials"}
        client = form.get("client_id", "")
        wait = self.limiter.allow(f"token:{client}", 20)
        if wait:
            return 429, {"error": "slow_down", "error_description": f"retry in {wait:.0f}s"}
        self.reload_keys_if_changed()
        cc = self.cfg.clients.get(client)
        if cc is None or cc.type != "client_credentials" or not self.store.check_secret(client, form.get("client_secret", "")):
            return 401, {"error": "invalid_client", "error_description": "unknown client or wrong secret"}
        asked = scope_list(form.get("scope")) or cc.scopes
        extra = sorted(set(asked) - set(cc.scopes))
        if extra:
            return 400, {"error": "invalid_scope", "error_description": f"not allowed for {client}: {' '.join(extra)}"}
        token = issue_access_token(self.store, client, asked, self.cfg.token_ttl_seconds)
        self.audit.write(event="token", client=client, scope=" ".join(sorted(asked)))
        return 200, {"access_token": token, "token_type": "Bearer", "expires_in": self.cfg.token_ttl_seconds,
                     "scope": " ".join(sorted(asked))}

    # ------------------------------------------------------------ discovery
    def registry(self, identity: Identity) -> dict:
        base = self.cfg.gateway_url
        servers = []
        for name, sc in self.cfg.servers.items():
            tools = [{"name": t["name"], "description": t.get("description", ""),
                      "scope": required_scope(t, name), "read_only": t.get("annotations", {}).get("readOnlyHint", True)}
                     for t in self.catalog.tools.get(name, {}).values() if visible(t, name, identity)]
            servers.append({"name": name, "title": sc.title, "description": sc.description, "owner": sc.owner,
                            "tags": sc.tags, "endpoint": f"{base}/mcp/{name}", "transport": "streamable-http",
                            "health": self.catalog.status.get(name, {}).get("status", "unknown"),
                            "allowed": identity.can_use_server(name), "tools": tools})
        return {"hub": "local-mcp-hub", "version": __version__, "combined_endpoint": f"{base}/mcp",
                "token_endpoint": f"{base}/oauth/token", "protocol_versions": list(SUPPORTED_VERSIONS),
                "you": {"client": identity.client, "scopes": sorted(identity.scopes), "via": identity.via},
                "servers": servers}

    # ------------------------------------------------------------ MCP routing
    def route_one(self, server: str, message: dict, raw: bytes, identity: Identity, rid: str, headers):
        """POST /mcp/<server>: pass the message through, with scope checks and a filtered tools/list."""
        method = message.get("method")
        if method == "tools/call":
            name = (message.get("params") or {}).get("name", "")
            tool = self.catalog.tool(server, name)
            if tool is not None and not visible(tool, server, identity):
                return 200, rpc_result(message.get("id"), tool_error(
                    f"access denied: {name} needs scope {required_scope(tool, server)}")), "deny", name
        status, out_headers, body = forward(self.cfg, self.store, server, raw, identity, rid, headers)
        tool_name = (message.get("params") or {}).get("name") if method == "tools/call" else None
        if status == 202:
            return 202, None, "allow", tool_name
        try:
            reply = json.loads(body) if body else None
        except json.JSONDecodeError:
            return 502, {"error": f"server '{server}' sent a reply that is not JSON"}, "error", tool_name
        if method == "tools/list" and isinstance(reply, dict) and "result" in reply:
            reply["result"]["tools"] = [t for t in reply["result"].get("tools", []) if visible(t, server, identity)]
        decision = "allow" if status == 200 else "error"
        if isinstance(reply, dict) and (reply.get("error") or (reply.get("result") or {}).get("isError")):
            decision = "tool_error"
        return status, reply, decision, tool_name

    def route_combined(self, message: dict, identity: Identity, rid: str, headers):
        """POST /mcp: one MCP server made of every server this caller may use."""
        msg_id, method, params = message.get("id"), message.get("method"), message.get("params") or {}
        allowed = [s for s in self.cfg.servers if identity.can_use_server(s)]
        if msg_id is None:
            return 202, None, "allow", None
        if method == "initialize":
            asked = params.get("protocolVersion")
            lines = [f"- {s}: {self.cfg.servers[s].description}" for s in allowed]
            return 200, rpc_result(msg_id, {
                "protocolVersion": asked if asked in SUPPORTED_VERSIONS else LATEST_VERSION,
                "capabilities": {"tools": {"listChanged": False}, "resources": {"listChanged": False, "subscribe": False}},
                "serverInfo": {"name": "local-mcp-hub", "title": "Local MCP hub", "version": __version__},
                "instructions": "Shared DevOps tools on this laptop. Tool names are <server>__<tool>.\n" + "\n".join(lines),
            }), "allow", None
        if method == "ping":
            return 200, rpc_result(msg_id, {}), "allow", None
        if method == "tools/list":
            tools = []
            for server in allowed:
                for t in self.catalog.tools.get(server, {}).values():
                    if visible(t, server, identity):
                        entry = dict(t, name=f"{server}{SEPARATOR}{t['name']}",
                                     description=f"[{self.cfg.servers[server].title}] {t.get('description', '')}")
                        entry["_meta"] = dict(t.get("_meta") or {}, **{"localhub/server": server})
                        tools.append(entry)
            return 200, rpc_result(msg_id, {"tools": tools}), "allow", None
        if method == "tools/call":
            full = params.get("name", "")
            server, _, name = full.partition(SEPARATOR)
            if server not in self.cfg.servers or not name:
                return 200, rpc_error(msg_id, -32602, f"unknown tool: {full}"), "error", full
            if not identity.can_use_server(server):
                return 200, rpc_result(msg_id, tool_error(f"access denied: no scope for server {server}")), "deny", full
            inner = dict(message, params=dict(params, name=name))
            status, reply, decision, _ = self.route_one(server, inner, json.dumps(inner).encode(), identity, rid, headers)
            return status, reply, decision, full
        if method in ("resources/list", "resources/read"):
            merged, last_error = [], None
            for server in allowed:
                if not identity.has(f"{server}:read") or not self.catalog.has_resources(server):
                    continue
                inner = json.dumps(message).encode()
                status, _, body = forward(self.cfg, self.store, server, inner, identity, rid, headers)
                try:
                    reply = json.loads(body)
                except json.JSONDecodeError:
                    continue
                if "result" in reply:
                    if method == "resources/read":
                        return 200, reply, "allow", None
                    merged.extend(reply["result"].get("resources", []))
                else:
                    last_error = reply.get("error")
            if method == "resources/list":
                return 200, rpc_result(msg_id, {"resources": merged}), "allow", None
            return 200, {"jsonrpc": "2.0", "id": msg_id,
                         "error": last_error or {"code": -32002, "message": "resource not found"}}, "error", None
        if method == "resources/templates/list":
            return 200, rpc_result(msg_id, {"resourceTemplates": []}), "allow", None
        return 200, rpc_error(msg_id, METHOD_NOT_FOUND, f"method not found: {method}"), "error", None


def make_gateway_handler(gw: Gateway):
    cfg = gw.cfg

    class Handler(JsonHandler):
        def deny_auth(self, exc: Exception, rid: str):
            gw.audit.write(event="auth_failed", path=self.path, reason=str(exc), request_id=rid)
            self.send_json(401, {"error": "invalid_token", "error_description": str(exc)},
                           {"WWW-Authenticate": 'Bearer realm="local-mcp-hub", error="invalid_token"', "X-Request-Id": rid})

        def signed_in(self, rid: str) -> Identity | None:
            try:
                identity = gw.authenticate(self.headers)
            except AuthError as exc:
                self.drain_body()
                self.deny_auth(exc, rid)
                return None
            limit = cfg.clients[identity.client].rate_limit_per_minute or cfg.rate_limit_per_minute
            wait = gw.limiter.allow(identity.client, limit)
            if wait:
                self.drain_body()
                gw.audit.write(event="rate_limited", client=identity.client, request_id=rid)
                self.send_json(429, {"error": "rate_limited", "retry_after_seconds": round(wait, 1)},
                               {"Retry-After": str(max(1, round(wait))), "X-Request-Id": rid})
                return None
            return identity

        def do_GET(self):
            rid = uuid.uuid4().hex[:16]
            path = self.path.split("?")[0]
            if path == "/healthz":
                return self.send_json(200, {"status": "ok", "version": __version__,
                                            "servers": {n: s.get("status") for n, s in gw.catalog.status.items()}})
            if path == "/registry":
                identity = self.signed_in(rid)
                if identity:
                    gw.audit.write(event="registry", client=identity.client, request_id=rid)
                    self.send_json(200, gw.registry(identity), {"X-Request-Id": rid})
                return None
            if path == "/mcp" or path.startswith("/mcp/"):
                return self.send_empty(405, {"Allow": "POST"})
            self.send_json(404, {"error": "not found", "try": ["/healthz", "/registry", "/oauth/token", "/mcp"]})

        def do_DELETE(self):
            self.send_empty(405, {"Allow": "POST"})

        def do_POST(self):
            rid = uuid.uuid4().hex[:16]
            path = self.path.split("?")[0]
            if not origin_allowed(self.headers.get("Origin")):
                self.drain_body()
                return self.send_json(403, {"error": "origin not allowed"})
            if path == "/oauth/token":
                return self.token(rid)
            if path != "/mcp" and not path.startswith("/mcp/"):
                self.drain_body()
                return self.send_json(404, {"error": "not found"})
            server = path[len("/mcp/"):] if path.startswith("/mcp/") else None
            if server is not None and server not in cfg.servers:
                self.drain_body()
                return self.send_json(404, {"error": f"no server '{server}'", "servers": list(cfg.servers)})
            identity = self.signed_in(rid)
            if identity is None:
                return None
            if server and not identity.can_use_server(server):
                self.drain_body()
                gw.audit.write(event="mcp", client=identity.client, server=server, decision="deny",
                               reason="no scope for server", request_id=rid)
                return self.send_json(403, {"error": "insufficient_scope",
                                            "error_description": f"{identity.client} has no scope for {server}"},
                                      {"X-Request-Id": rid})
            if not self.protocol_header_ok():
                self.drain_body()
                return self.send_json(400, rpc_error(None, INVALID_REQUEST, "unsupported MCP-Protocol-Version"))
            length = int(self.headers.get("Content-Length") or 0)
            if length > 1_000_000:
                self.drain_body()
                return self.send_json(413, {"error": "request body too large"})
            raw = self.rfile.read(length) if length else b""
            try:
                message = json.loads(raw or b"null")
            except json.JSONDecodeError as exc:
                return self.send_json(400, rpc_error(None, PARSE_ERROR, f"invalid JSON: {exc.msg}"))
            if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
                return self.send_json(400, rpc_error(None, INVALID_REQUEST,
                                                     "send one JSON-RPC 2.0 message (batches are not supported)"))
            started = time.monotonic()
            if server:
                status, reply, decision, tool = gw.route_one(server, message, raw, identity, rid, self.headers)
            else:
                status, reply, decision, tool = gw.route_combined(message, identity, rid, self.headers)
            args = (message.get("params") or {}).get("arguments")
            gw.audit.write(event="mcp", client=identity.client, server=server or "*", method=message.get("method"),
                           tool=tool, decision=decision, status=status,
                           ms=round((time.monotonic() - started) * 1000, 1),
                           arg_names=sorted(args) if isinstance(args, dict) else None, request_id=rid)
            if reply is None:
                return self.send_empty(202, {"X-Request-Id": rid})
            self.send_json(status, reply, {"X-Request-Id": rid})

        def token(self, rid: str):
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(min(length, 10_000)).decode("utf-8", "replace") if length else ""
            if "json" in (self.headers.get("Content-Type") or ""):
                try:
                    form = {k: str(v) for k, v in json.loads(raw or "{}").items()}
                except (json.JSONDecodeError, AttributeError):
                    form = {}
            else:
                form = {k: v[0] for k, v in urllib.parse.parse_qs(raw).items()}
            status, payload = gw.token_response(form, self.headers)
            self.send_json(status, payload, {"X-Request-Id": rid, "Pragma": "no-cache"})

    return Handler


def serve_gateway(cfg: HubConfig) -> None:
    gw = Gateway(cfg)
    gw.catalog.refresh()
    gw.catalog.start()
    httpd = ThreadingHTTPServer((cfg.host, cfg.gateway_port), make_gateway_handler(gw))
    if cfg.tls_cert:
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(cfg.tls_cert, cfg.tls_key or None)
        httpd.socket = context.wrap_socket(httpd.socket, server_side=True)
    run_http(httpd, f"Hub gateway ({cfg.scheme})")
