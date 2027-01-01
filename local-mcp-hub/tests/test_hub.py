"""End-to-end tests: start the real hub on free ports, then call it the way apps and AI clients do.

    python -m unittest discover -s tests -v        (from the local-mcp-hub folder)

Standard library only. The official MCP SDK test and the Node.js test run only when
those are installed, and say SKIP otherwise.
"""
from __future__ import annotations

import base64
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HUB_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HUB_DIR))

from mcphub import auth                                  # noqa: E402
from mcphub.client import HubClient, ToolCallError        # noqa: E402

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))
PY = sys.executable


def free_ports(count: int) -> list[int]:
    socks, ports = [], []
    for _ in range(count):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        socks.append(s)
        ports.append(s.getsockname()[1])
    for s in socks:
        s.close()
    return ports


def write_config(folder: Path, extra: str = "", tls: tuple[str, str] | None = None) -> tuple[Path, list[int]]:
    """A copy of hub.toml with free ports, a private home and absolute data paths."""
    ports = free_ports(5)
    text = (HUB_DIR / "hub.toml").read_text(encoding="utf-8")
    text = text.replace("gateway_port = 8800", f"gateway_port = {ports[0]}")
    for i, old in enumerate((8811, 8812, 8813, 8814), start=1):
        text = text.replace(f"port = {old}", f"port = {ports[i]}")
    text = text.replace('home = ".hub"', f'home = "{(folder / "home").as_posix()}"')
    text = text.replace('data = "data/', f'data = "{(HUB_DIR / "data").as_posix()}/')
    text = text.replace("catalog_refresh_seconds = 30", "catalog_refresh_seconds = 2")
    if tls:
        text = text.replace('tls_cert = ""', f'tls_cert = "{tls[0]}"').replace('tls_key = ""', f'tls_key = "{tls[1]}"')
    path = folder / "hub.toml"
    path.write_text(text + extra, encoding="utf-8")
    return path, ports


def hub_env(config: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("HUB_", "HTTP_PROXY", "HTTPS_PROXY"))}
    env.update(HUB_CONFIG=str(config), PYTHONIOENCODING="utf-8")
    return env


def wait_for(url: str, seconds: float = 30, context=None) -> bool:
    opener = OPENER if context is None else urllib.request.build_opener(
        urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=context))
    deadline = time.time() + seconds
    while time.time() < deadline:
        try:
            with opener.open(url, timeout=1) as r:
                if r.status == 200:
                    return True
        except Exception:
            time.sleep(0.2)
    return False


EXTRA_CLIENTS = """
[clients.tiny-limit]
type = "client_credentials"
scopes = ["sast:read"]
rate_limit_per_minute = 3
"""


class HubTests(unittest.TestCase):
    """The supervisor starts every server and the gateway, as on the laptop."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="mcphub-test-"))
        cls.config, cls.ports = write_config(cls.tmp, EXTRA_CLIENTS)
        cls.env = hub_env(cls.config)
        cls.home = cls.tmp / "home"
        subprocess.run([PY, str(HUB_DIR / "hub.py"), "init"], env=cls.env, check=True, capture_output=True)
        cls.log = open(cls.tmp / "supervisor-out.log", "w")
        cls.proc = subprocess.Popen([PY, str(HUB_DIR / "hub.py"), "run"], env=cls.env, cwd=HUB_DIR,
                                    stdout=cls.log, stderr=subprocess.STDOUT)
        cls.url = f"http://127.0.0.1:{cls.ports[0]}"
        if not wait_for(f"{cls.url}/healthz"):
            cls.tearDownClass()
            raise RuntimeError("the hub did not start; see " + str(cls.tmp / "supervisor-out.log"))
        deadline = time.time() + 20   # wait until the gateway has seen every server
        while time.time() < deadline:
            status = json.loads(OPENER.open(f"{cls.url}/healthz").read())["servers"]
            if all(v == "up" for v in status.values()):
                break
            time.sleep(0.3)

    @classmethod
    def tearDownClass(cls):
        (cls.home / "run").mkdir(parents=True, exist_ok=True)
        (cls.home / "run" / "stop").write_text("stop")
        try:
            cls.proc.wait(20)
        except subprocess.TimeoutExpired:
            cls.proc.kill()
        cls.log.close()
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # ------------------------------------------------------------ helpers
    def secret(self, client: str) -> str:
        return (self.home / "credentials" / f"{client}.txt").read_text().strip()

    def hub(self, client: str) -> HubClient:
        value = self.secret(client)
        if value.startswith("hubk_"):
            return HubClient(self.url, client, api_key=value)
        return HubClient(self.url, client, value)

    def post(self, url: str, payload, headers: dict | None = None, raw: bytes | None = None):
        body = raw if raw is not None else json.dumps(payload).encode()
        req = urllib.request.Request(url, data=body, method="POST",
                                     headers={"Content-Type": "application/json", **(headers or {})})
        try:
            with OPENER.open(req, timeout=10) as r:
                data = r.read()
                return r.status, r.headers, json.loads(data) if data else None
        except urllib.error.HTTPError as e:
            data = e.read()
            return e.code, e.headers, json.loads(data) if data else None

    def bearer(self, client: str) -> dict:
        return {"Authorization": f"Bearer {self.hub(client).token()}"}

    def rpc(self, method: str, params=None, msg_id=1) -> dict:
        return {"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params or {}}

    def run_app(self, *args, client_env=None):
        env = dict(self.env, HUB_URL=self.url, HUB_HOME=str(self.home), **(client_env or {}))
        return subprocess.run([PY, *args], cwd=HUB_DIR, env=env, capture_output=True, text=True, timeout=120)

    # ------------------------------------------------------------ discovery and sign-in
    def test_registry_lists_every_server_and_caller(self):
        reg = self.hub("release-gate").registry()
        self.assertEqual({s["name"] for s in reg["servers"]}, {"sast", "dast", "nexus", "kb"})
        self.assertTrue(all(s["health"] == "up" for s in reg["servers"]))
        self.assertEqual(reg["you"]["client"], "release-gate")
        self.assertTrue(all(s["endpoint"].startswith(self.url + "/mcp/") for s in reg["servers"]))

    def test_token_needs_the_right_secret(self):
        status, headers, body = self.post(f"{self.url}/oauth/token", None, {
            "Content-Type": "application/x-www-form-urlencoded"},
            raw=b"grant_type=client_credentials&client_id=release-gate&client_secret=wrong")
        self.assertEqual(status, 401)
        self.assertEqual(body["error"], "invalid_client")

    def test_token_rejects_other_grants_and_api_key_clients(self):
        status, _, body = self.post(f"{self.url}/oauth/token", {"grant_type": "password"})
        self.assertEqual((status, body["error"]), (400, "unsupported_grant_type"))
        status, _, body = self.post(f"{self.url}/oauth/token", {
            "grant_type": "client_credentials", "client_id": "claude-code", "client_secret": self.secret("claude-code")})
        self.assertEqual(status, 401, "an API key client cannot use the token endpoint")

    def test_a_token_can_ask_for_fewer_scopes_but_not_more(self):
        status, _, body = self.post(f"{self.url}/oauth/token", {
            "grant_type": "client_credentials", "client_id": "release-gate",
            "client_secret": self.secret("release-gate"), "scope": "sast:read"})
        self.assertEqual(status, 200)
        token = body["access_token"]
        status, _, _ = self.post(f"{self.url}/mcp/nexus", self.rpc("tools/list"), {"Authorization": f"Bearer {token}"})
        self.assertEqual(status, 403, "a sast-only token must not reach nexus")
        status, _, body = self.post(f"{self.url}/oauth/token", {
            "grant_type": "client_credentials", "client_id": "release-gate",
            "client_secret": self.secret("release-gate"), "scope": "kb:write"})
        self.assertEqual((status, body["error"]), (400, "invalid_scope"))

    def test_no_or_bad_token_gets_401(self):
        status, headers, _ = self.post(f"{self.url}/mcp", self.rpc("tools/list"))
        self.assertEqual(status, 401)
        self.assertIn("Bearer", headers["WWW-Authenticate"])
        token = self.hub("release-gate").token()
        tampered = token[:-3] + ("aaa" if not token.endswith("aaa") else "bbb")
        self.assertEqual(self.post(f"{self.url}/mcp", self.rpc("tools/list"),
                                   {"Authorization": f"Bearer {tampered}"})[0], 401)
        head = base64.urlsafe_b64encode(b'{"alg":"none"}').rstrip(b"=").decode()
        none_token = f"{head}.{token.split('.')[1]}."
        self.assertEqual(self.post(f"{self.url}/mcp", self.rpc("tools/list"),
                                   {"Authorization": f"Bearer {none_token}"})[0], 401)
        self.assertEqual(self.post(f"{self.url}/mcp", self.rpc("tools/list"),
                                   {"Authorization": "Bearer hubk_not-a-real-key"})[0], 401)

    def test_servers_refuse_calls_that_skip_the_gateway(self):
        sast = f"http://127.0.0.1:{self.ports[1]}/mcp"
        self.assertEqual(self.post(sast, self.rpc("tools/list"))[0], 401)
        ident = auth.Identity("release-gate", frozenset({"sast:read"}))
        forged = auth.issue_assertion(b"x" * 32, ident, "sast", "r1")
        self.assertEqual(self.post(sast, self.rpc("tools/list"), {"X-Hub-Assertion": forged})[0], 401)
        real_key = auth.KeyStore.load(self.home).internal_key
        for_dast = auth.issue_assertion(real_key, ident, "dast", "r2")
        self.assertEqual(self.post(sast, self.rpc("tools/list"), {"X-Hub-Assertion": for_dast})[0], 401,
                         "an assertion for one server must not open another")
        app_token = self.hub("release-gate").token()
        self.assertEqual(self.post(sast, self.rpc("tools/list"), {"Authorization": f"Bearer {app_token}"})[0], 401,
                         "an app's own token must not work on a server (no token passthrough)")

    def test_browser_origins_from_the_internet_are_refused(self):
        headers = {**self.bearer("release-gate"), "Origin": "https://evil.example"}
        self.assertEqual(self.post(f"{self.url}/mcp", self.rpc("ping"), headers)[0], 403)
        headers["Origin"] = "http://localhost:3000"
        self.assertEqual(self.post(f"{self.url}/mcp", self.rpc("ping"), headers)[0], 200)
        self.assertEqual(self.post(f"http://127.0.0.1:{self.ports[2]}/mcp", self.rpc("ping"),
                                   {"Origin": "https://evil.example"})[0], 403)

    def test_replies_cannot_be_read_as_html(self):
        body = json.dumps(self.rpc("tools/call", {"name": "<script>alert(1)</script>", "arguments": {}})).encode()
        req = urllib.request.Request(f"{self.url}/mcp/sast", data=body, method="POST",
                                     headers={"Content-Type": "application/json", **self.bearer("release-gate")})
        with OPENER.open(req, timeout=10) as r:
            raw, headers = r.read(), r.headers
        self.assertNotIn(b"<", raw)
        self.assertIn("<script>", json.loads(raw)["error"]["message"], "the data itself is unchanged")
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")

    # ------------------------------------------------------------ protocol details
    def test_streamable_http_rules(self):
        h = self.bearer("release-gate")
        req = urllib.request.Request(f"{self.url}/mcp", headers=h)
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            OPENER.open(req)
        self.assertEqual(ctx.exception.code, 405, "GET has no event stream here")
        ctx.exception.close()
        status, _, body = self.post(f"{self.url}/mcp/sast", [self.rpc("ping")], h)
        self.assertEqual(status, 400, "batches are not part of MCP since 2025-06-18")
        status, _, _ = self.post(f"{self.url}/mcp/sast", self.rpc("ping"), {**h, "MCP-Protocol-Version": "1999-01-01"})
        self.assertEqual(status, 400)
        status, _, body = self.post(f"{self.url}/mcp/sast", {"jsonrpc": "2.0", "method": "notifications/initialized"}, h)
        self.assertEqual((status, body), (202, None))
        for path in ("/mcp", "/mcp/sast"):
            status, _, body = self.post(f"{self.url}{path}", self.rpc("server/discover"), h)
            self.assertEqual(body["error"]["code"], -32601, "newer clients then fall back to initialize")
        status, _, body = self.post(f"{self.url}/mcp/sast", self.rpc("initialize", {"protocolVersion": "2025-03-26"}), h)
        self.assertEqual(body["result"]["protocolVersion"], "2025-03-26")
        status, _, body = self.post(f"{self.url}/mcp/sast", self.rpc("initialize", {"protocolVersion": "2030-01-01"}), h)
        self.assertEqual(body["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual(self.post(f"{self.url}/mcp/nope", self.rpc("ping"), h)[0], 404)

    def test_tool_arguments_are_validated(self):
        h = self.bearer("release-gate")
        cases = [({}, "missing"), ({"project": "orders-api", "extra": 1}, "unknown"),
                 ({"project": "orders-api", "min_severity": "huge"}, "one of"),
                 ({"project": "orders-api", "limit": 0}, ">=")]
        for args, words in cases:
            _, _, body = self.post(f"{self.url}/mcp/sast", self.rpc("tools/call", {"name": "get_findings", "arguments": args}), h)
            self.assertEqual(body["error"]["code"], -32602, args)
            self.assertIn(words, body["error"]["message"])

    def test_tool_errors_are_readable(self):
        with self.assertRaises(ToolCallError) as ctx:
            self.hub("release-gate").session("sast").call_tool("get_findings", {"project": "no-such-app"})
        self.assertIn("Known projects", str(ctx.exception))

    # ------------------------------------------------------------ least privilege
    def test_combined_endpoint_shows_only_allowed_tools(self):
        names = {t["name"] for t in self.hub("claude-code").session().list_tools()}
        self.assertIn("nexus__check_policy", names)
        self.assertIn("kb__search_kb", names)
        self.assertNotIn("kb__propose_article", names, "claude-code has no kb:write")
        editor = {t["name"] for t in self.hub("kb-editor").session().list_tools()}
        self.assertEqual(editor, {"kb__search_kb", "kb__get_article", "kb__propose_article"})

    def test_write_tool_needs_write_scope(self):
        with self.assertRaises(ToolCallError) as ctx:
            self.hub("claude-code").session().call_tool("kb__propose_article", {"title": "T", "body": "B"})
        self.assertIn("kb:write", str(ctx.exception))
        with self.assertRaises(ToolCallError):
            self.hub("claude-code").session("kb").call_tool("propose_article", {"title": "T", "body": "B"})
        result = self.hub("kb-editor").session("kb").call_tool(
            "propose_article", {"title": "Restarting a stuck runner", "body": "Steps...", "tags": ["ci"]})
        self.assertTrue(result["saved"])
        draft = (self.home / "kb-drafts" / result["draft"]).read_text()
        self.assertIn("proposed_by: kb-editor", draft)
        self.assertEqual(self.post(f"{self.url}/mcp/sast", self.rpc("tools/list"), self.bearer("kb-editor"))[0], 403)

    def test_rate_limit_per_client(self):
        hub = self.hub("tiny-limit")
        h = {"Authorization": f"Bearer {hub.token()}"}
        codes = [self.post(f"{self.url}/mcp/sast", self.rpc("ping"), h)[0] for _ in range(4)]
        self.assertEqual(codes[:3], [200, 200, 200])
        self.assertEqual(codes[3], 429)

    # ------------------------------------------------------------ the servers' tools
    def test_devops_tools_answer(self):
        hub = self.hub("release-gate")
        policy = hub.session("nexus").call_tool("check_policy", {"name": "orders-api", "version": "2.4.1"})
        self.assertEqual(policy["verdict"], "fail")
        self.assertEqual(hub.session("nexus").call_tool("check_policy", {"name": "orders-api", "version": "2.5.0-SNAPSHOT"})["verdict"], "fail")
        self.assertEqual(hub.session("nexus").call_tool("latest_version", {"name": "orders-api"})["version"], "2.4.1")
        gate = hub.session("sast").call_tool("quality_gate", {"project": "orders-api"})
        self.assertFalse(gate["passed"])
        self.assertEqual(gate["counts"]["high"], 2, "the suppressed finding must not count")
        self.assertEqual(hub.session("sast").call_tool("quality_gate", {"project": "inventory-worker"})["counts"]["critical"], 1)
        alerts = hub.session("dast").call_tool("get_alerts", {"target": "https://orders-api.test.local", "min_risk": "high"})
        self.assertEqual([a["plugin_id"] for a in alerts["alerts"]], ["40018"])
        hits = hub.session("kb").call_tool("search_kb", {"query": "python.lang.security.audit.formatted-sql-query"})
        self.assertEqual(hits["results"][0]["id"], "fix-sql-injection")

    def test_resources_through_both_endpoints(self):
        combined = self.hub("claude-code").session()
        uris = {r["uri"] for r in combined.list_resources()}
        self.assertIn("kb://articles/policy-waiver", uris)
        self.assertIn("waiver", combined.read_resource("kb://articles/policy-waiver").lower())
        self.assertTrue(self.hub("release-gate").session("kb").list_resources())

    def test_audit_log_records_calls_but_not_argument_values(self):
        marker = "audit-probe-7f3a"
        with self.assertRaises(ToolCallError):
            self.hub("release-gate").session("sast").call_tool("get_findings", {"project": marker})
        time.sleep(0.2)
        text = (self.home / "logs" / "audit.jsonl").read_text()
        self.assertNotIn(marker, text)
        events = [json.loads(line) for line in text.splitlines()]
        call = [e for e in events if e.get("tool") == "get_findings" and e.get("client") == "release-gate"][-1]
        self.assertEqual(call["arg_names"], ["project"])
        self.assertTrue(call["request_id"])

    # ------------------------------------------------------------ running it
    def test_supervisor_restarts_a_crashed_server(self):
        state_path = self.home / "run" / "supervisor.json"
        old_pid = json.loads(state_path.read_text())["children"]["dast"]["pid"]
        if os.name == "nt":
            subprocess.run(["taskkill", "/PID", str(old_pid), "/F"], capture_output=True)
        else:
            os.kill(old_pid, 9)
        deadline = time.time() + 30
        new_pid = old_pid
        while time.time() < deadline:
            try:
                new_pid = json.loads(state_path.read_text())["children"]["dast"]["pid"]
            except (json.JSONDecodeError, OSError):
                pass
            if new_pid and new_pid != old_pid and wait_for(f"http://127.0.0.1:{self.ports[2]}/healthz", 1):
                break
            time.sleep(0.3)
        self.assertNotEqual(new_pid, old_pid)
        self.assertTrue(self.hub("release-gate").session("dast").call_tool("list_scans")["scans"])

    def test_rotating_an_api_key_stops_the_old_one(self):
        old = self.secret("claude-code")
        subprocess.run([PY, str(HUB_DIR / "hub.py"), "rotate", "claude-code"], env=self.env, check=True,
                       capture_output=True)
        new = self.secret("claude-code")
        self.assertNotEqual(old, new)
        self.assertEqual(self.post(f"{self.url}/mcp", self.rpc("ping"), {"Authorization": f"Bearer {old}"})[0], 401)
        self.assertEqual(self.post(f"{self.url}/mcp", self.rpc("ping"), {"Authorization": f"Bearer {new}"})[0], 200)

    def test_status_command(self):
        out = subprocess.run([PY, str(HUB_DIR / "hub.py"), "status"], env=self.env, capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertEqual(out.stdout.count(" up"), 5)

    # ------------------------------------------------------------ the sample apps
    def test_release_gate_app(self):
        blocked = self.run_app("apps/release_gate.py", "orders-api", "2.4.1")
        self.assertEqual(blocked.returncode, 1, blocked.stderr)
        self.assertIn("BLOCKED: 4 blocker(s)", blocked.stdout)
        self.assertIn("kb://articles/fix-sql-injection", blocked.stdout)
        passed = self.run_app("apps/release_gate.py", "customer-portal", "1.8.0")
        self.assertEqual(passed.returncode, 0, passed.stdout + passed.stderr)
        self.assertIn("PASSED", passed.stdout)
        missing = self.run_app("apps/release_gate.py", "orders-api", "9.9.9")
        self.assertEqual(missing.returncode, 2)

    def test_release_gate_with_environment_credentials(self):
        out = self.run_app("apps/release_gate.py", "customer-portal", "1.8.0", client_env={
            "HUB_CLIENT_ID": "release-gate", "HUB_CLIENT_SECRET": "wrong"})
        self.assertEqual(out.returncode, 2)
        self.assertIn("sign-in failed", out.stderr)

    def test_ai_assistant_offline(self):
        out = self.run_app("apps/ai_assistant.py", "Can orders-api 2.4.1 be released? How do I fix it?")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("nexus__check_policy", out.stdout)
        self.assertIn("fail", out.stdout)
        self.assertIn("kb://articles/", out.stdout)

    def test_ai_assistant_loop_with_a_fake_ollama(self):
        spec = importlib.util.spec_from_file_location("ai_assistant", HUB_DIR / "apps" / "ai_assistant.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        seen = []

        class FakeOllama(BaseHTTPRequestHandler):
            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                seen.append(body)
                if not any(m["role"] == "tool" for m in body["messages"]):
                    message = {"role": "assistant", "content": "", "tool_calls": [
                        {"function": {"name": "nexus__latest_version", "arguments": '{"name": "orders-api"}'}}]}
                else:
                    tool = [m for m in body["messages"] if m["role"] == "tool"][-1]
                    message = {"role": "assistant", "content": "Latest is " + json.loads(tool["content"])["version"]}
                data = json.dumps({"message": message}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def log_message(self, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOllama)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            model = module.OllamaModel(f"http://127.0.0.1:{server.server_address[1]}", "test-model")
            answer = module.run_agent(self.hub("ai-assistant"), model, "latest orders-api?", show=lambda *_: None)
        finally:
            server.shutdown()
            server.server_close()
        self.assertEqual(answer, "Latest is 2.4.1")
        self.assertIn("nexus__latest_version", {t["function"]["name"] for t in seen[0]["tools"]})
        self.assertEqual(seen[0]["model"], "test-model")

    @unittest.skipUnless(shutil.which("node"), "Node.js is not installed")
    def test_node_client(self):
        env = dict(self.env, HUB_URL=self.url, HUB_CLIENT_SECRET=self.secret("release-gate"))
        out = subprocess.run(["node", "apps/node_client.mjs"], cwd=HUB_DIR, env=env, capture_output=True,
                             text=True, timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("Latest orders-api release: 2.4.1", out.stdout)

    @unittest.skipUnless(importlib.util.find_spec("mcp") and importlib.util.find_spec("httpx2"),
                         "the official MCP Python SDK 2.x is not installed (pip install 'mcp>=2.3,<3')")
    def test_official_mcp_sdk_client(self):
        out = self.run_app("apps/sdk_client.py", client_env={"HUB_API_KEY": self.secret("claude-code")})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertIn("14 tools", out.stdout)
        self.assertIn("'passed': False", out.stdout)
        self.assertIn("needs scope kb:write", out.stdout)


class TokenTests(unittest.TestCase):
    """The JWT checks on their own. Never weaken these to make another test pass."""

    key = b"k" * 32

    def token(self, **claims):
        base = {"iss": auth.ISSUER, "aud": "aud-1", "sub": "app", "exp": time.time() + 60}
        base.update(claims)
        return auth.jwt_encode({k: v for k, v in base.items() if v is not None}, self.key)

    def test_good_token(self):
        self.assertEqual(auth.jwt_decode(self.token(), self.key, audience="aud-1")["sub"], "app")

    def test_bad_tokens(self):
        cases = {"expired": self.token(exp=time.time() - 120), "wrong audience": self.token(aud="other"),
                 "wrong issuer": self.token(iss="someone"), "no subject": self.token(sub=None),
                 "not yet valid": self.token(nbf=time.time() + 600), "malformed": "abc.def",
                 "other key": auth.jwt_encode({"iss": auth.ISSUER, "aud": "aud-1", "sub": "a", "exp": time.time() + 60},
                                              b"z" * 32)}
        for label, token in cases.items():
            with self.assertRaises(auth.AuthError, msg=label):
                auth.jwt_decode(token, self.key, audience="aud-1")

    def test_algorithm_none_is_refused(self):
        good = self.token()
        head = base64.urlsafe_b64encode(b'{"alg":"none","typ":"JWT"}').rstrip(b"=").decode()
        with self.assertRaises(auth.AuthError):
            auth.jwt_decode(f"{head}.{good.split('.')[1]}.", self.key, audience="aud-1")

    def test_secrets_are_stored_as_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = auth.KeyStore.create(Path(tmp))
            value = store.new_secret("app", "api_key")
            self.assertTrue(value.startswith("hubk_"))
            self.assertNotIn(value, (Path(tmp) / "keys.json").read_text())
            self.assertEqual(store.client_for_api_key(value), "app")
            self.assertFalse(store.check_secret("app", value + "x"))


class StartStopTests(unittest.TestCase):
    """hub.py start (in the background), status and stop: what you type on the laptop."""

    def test_start_status_stop(self):
        with tempfile.TemporaryDirectory() as tmp:
            config, ports = write_config(Path(tmp))
            env = hub_env(config)
            hub = [PY, str(HUB_DIR / "hub.py")]
            subprocess.run(hub + ["init"], env=env, check=True, capture_output=True)
            started = subprocess.run(hub + ["start"], env=env, capture_output=True, text=True, timeout=90)
            try:
                self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
                again = subprocess.run(hub + ["start"], env=env, capture_output=True, text=True, timeout=30)
                self.assertIn("already running", again.stdout)
            finally:
                stopped = subprocess.run(hub + ["stop"], env=env, capture_output=True, text=True, timeout=60)
            self.assertIn("stopped", stopped.stdout)
            status = subprocess.run(hub + ["status"], env=env, capture_output=True, text=True, timeout=60)
            self.assertNotEqual(status.returncode, 0)
            self.assertIn("not running", status.stdout)

    def test_servers_stop_when_the_supervisor_is_killed(self):
        """Task Manager or taskkill /F ends only the supervisor on Windows; its servers must not linger."""
        from mcphub.process import pid_alive
        with tempfile.TemporaryDirectory() as tmp:
            config, ports = write_config(Path(tmp))
            env = hub_env(config)
            hub = [PY, str(HUB_DIR / "hub.py")]
            subprocess.run(hub + ["init"], env=env, check=True, capture_output=True)
            started = subprocess.run(hub + ["start"], env=env, capture_output=True, text=True, timeout=90)
            self.assertEqual(started.returncode, 0, started.stdout + started.stderr)
            state = json.loads((Path(tmp) / "home" / "run" / "supervisor.json").read_text())
            children = [c["pid"] for c in state["children"].values()]
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(state["pid"]), "/F"], capture_output=True)   # no /T
            else:
                os.kill(state["pid"], 9)
            deadline = time.time() + 20
            while time.time() < deadline and any(pid_alive(pid) for pid in children):
                time.sleep(0.3)
            alive = [pid for pid in children if pid_alive(pid)]
            for pid in alive:
                subprocess.run(["taskkill", "/PID", str(pid), "/F"] if os.name == "nt" else ["kill", "-9", str(pid)],
                               capture_output=True)
            self.assertEqual(alive, [], "servers kept running after their supervisor died")

    def test_ports_in_use_give_a_clear_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            config, ports = write_config(Path(tmp))
            env = hub_env(config)
            subprocess.run([PY, str(HUB_DIR / "hub.py"), "init"], env=env, check=True, capture_output=True)
            blocker = socket.socket()
            blocker.bind(("127.0.0.1", ports[0]))
            blocker.listen()
            try:
                out = subprocess.run([PY, str(HUB_DIR / "hub.py"), "run"], env=env, capture_output=True,
                                     text=True, timeout=30)
            finally:
                blocker.close()
            self.assertNotEqual(out.returncode, 0)
            self.assertIn(f"gateway (port {ports[0]})", out.stderr)


@unittest.skipUnless(shutil.which("openssl"), "openssl is not installed, so no test certificate")
class TlsTests(unittest.TestCase):
    """Optional TLS on the gateway, with a certificate made for this test."""

    def test_gateway_over_https(self):
        import ssl
        with tempfile.TemporaryDirectory() as tmp:
            cert, key = Path(tmp) / "cert.pem", Path(tmp) / "key.pem"
            made = subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-days", "1",
                                   "-keyout", str(key), "-out", str(cert),
                                   # A unique name: a dev cert called CN=localhost in the system store
                                   # (ASP.NET, IIS Express) would otherwise be picked as the issuer.
                                   "-subj", "/CN=local-mcp-hub test",
                                   "-addext", "subjectAltName=DNS:localhost,IP:127.0.0.1"], capture_output=True)
            if made.returncode != 0:
                self.skipTest("this openssl cannot make a test certificate")
            config, ports = write_config(Path(tmp), tls=(cert.as_posix(), key.as_posix()))
            env = dict(hub_env(config), HUB_CA_FILE=str(cert))
            subprocess.run([PY, str(HUB_DIR / "hub.py"), "init"], env=env, check=True, capture_output=True)
            proc = subprocess.Popen([PY, str(HUB_DIR / "hub.py"), "run", "--only", "nexus,gateway"], env=env,
                                    cwd=HUB_DIR, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                context = ssl.create_default_context(cafile=str(cert))
                self.assertTrue(wait_for(f"https://localhost:{ports[0]}/healthz", 30, context))
                secret = (Path(tmp) / "home" / "credentials" / "release-gate.txt").read_text().strip()
                hub = HubClient(f"https://localhost:{ports[0]}", "release-gate", secret, ca_file=str(cert))
                deadline = time.time() + 15
                while time.time() < deadline and not hub.session("nexus").list_tools():
                    time.sleep(0.3)
                self.assertEqual(hub.session("nexus").call_tool("latest_version", {"name": "orders-api"})["version"], "2.4.1")
                with self.assertRaises(Exception):   # plain HTTP to a TLS port fails
                    OPENER.open(f"http://127.0.0.1:{ports[0]}/healthz", timeout=3)
            finally:
                (Path(tmp) / "home" / "run" / "stop").write_text("stop")   # the same as 'hub.py stop'
                try:
                    proc.wait(20)
                except subprocess.TimeoutExpired:
                    proc.kill()


class ConfigTests(unittest.TestCase):
    def test_shipped_config_is_consistent(self):
        from mcphub import config
        cfg = config.load(HUB_DIR / "hub.toml")
        self.assertEqual(cfg.host, "127.0.0.1", "ship the hub on loopback only")
        for name, server in cfg.servers.items():
            self.assertTrue(server.data_dir(cfg.hub_dir).is_dir(), name)
            importlib.import_module(server.module)
        for client in cfg.clients.values():
            for scope in client.scopes:
                self.assertRegex(scope, r"^[a-z0-9-]+:(read|write)$")
                self.assertIn(scope.split(":")[0], cfg.servers)

    def test_sample_advisories_are_fictional(self):
        text = " ".join(p.read_text(encoding="utf-8").lower() for p in (HUB_DIR / "data").rglob("*") if p.is_file())
        self.assertFalse(re.search(r"\bcve-\d{4}-\d+", text), "sample advisories are fictional (ADV-SAMPLE-...)")


if __name__ == "__main__":
    unittest.main()
