"""A small MCP client for apps on this laptop. Standard library only.

    from mcphub.client import HubClient
    hub = HubClient.from_env("release-gate")      # reads HUB_URL, HUB_CLIENT_ID, HUB_CLIENT_SECRET
    sast = hub.session("sast")                     # http://127.0.0.1:8800/mcp/sast
    print(sast.call_tool("list_projects"))

It does what any MCP client does over Streamable HTTP: POST one JSON-RPC message,
read the JSON (or a server-sent event stream) back. It gets and renews its own
15-minute token, so an app never handles the gateway's keys.
"""
from __future__ import annotations

import base64
import itertools
import json
import os
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

PROTOCOL_VERSION = "2025-11-25"


class HubError(Exception):
    pass


class ToolCallError(HubError):
    """The tool ran and returned isError: true (for example, access denied or bad input)."""


def _opener(url: str, ca_file: str | None):
    handlers = [urllib.request.ProxyHandler({})] if urllib.parse.urlsplit(url).hostname in (
        "127.0.0.1", "localhost", "::1") else []
    if url.startswith("https"):
        context = ssl.create_default_context()   # the system store, plus your own CA file if given
        if ca_file:
            context.load_verify_locations(ca_file)
        handlers.append(urllib.request.HTTPSHandler(context=context))
    return urllib.request.build_opener(*handlers)


class HubClient:
    def __init__(self, url: str = "http://127.0.0.1:8800", client_id: str = "", client_secret: str = "",
                 api_key: str = "", ca_file: str | None = None, timeout: float = 30):
        self.url = url.rstrip("/")
        self.client_id, self.client_secret, self.api_key = client_id, client_secret, api_key
        self.timeout = timeout
        self.opener = _opener(self.url, ca_file or os.environ.get("HUB_CA_FILE"))
        self._token, self._expires = "", 0.0

    @classmethod
    def from_env(cls, default_client: str = "", home: str | os.PathLike | None = None) -> "HubClient":
        """Credentials from HUB_* environment variables, else from the hub's local credentials folder."""
        client_id = os.environ.get("HUB_CLIENT_ID", default_client)
        secret = os.environ.get("HUB_CLIENT_SECRET", "")
        api_key = os.environ.get("HUB_API_KEY", "")
        if not (secret or api_key) and client_id:
            folder = Path(home or os.environ.get("HUB_HOME") or Path(__file__).resolve().parent.parent / ".hub")
            path = folder / "credentials" / f"{client_id}.txt"
            if path.exists():
                value = path.read_text(encoding="utf-8").strip()
                api_key, secret = (value, "") if value.startswith("hubk_") else ("", value)
        if not (secret or api_key):
            raise HubError(f"no credentials for {client_id!r}: set HUB_CLIENT_SECRET or run 'python hub.py init'")
        return cls(os.environ.get("HUB_URL", "http://127.0.0.1:8800"), client_id, secret, api_key)

    # ------------------------------------------------------------ HTTP
    def _request(self, method: str, path: str, body: bytes | None = None, headers: dict | None = None):
        req = urllib.request.Request(self.url + path, data=body, method=method, headers=headers or {})
        try:
            with self.opener.open(req, timeout=self.timeout) as resp:
                return resp.status, resp.headers, resp.read()
        except urllib.error.HTTPError as exc:
            return exc.code, exc.headers, exc.read()
        except urllib.error.URLError as exc:
            raise HubError(f"cannot reach the hub at {self.url} ({exc.reason}). Is it running? python hub.py status") from exc

    def token(self) -> str:
        if self.api_key:
            return self.api_key
        if self._token and time.time() < self._expires - 60:
            return self._token
        basic = base64.b64encode(f"{urllib.parse.quote(self.client_id)}:{urllib.parse.quote(self.client_secret)}".encode()).decode()
        status, _, body = self._request("POST", "/oauth/token", b"grant_type=client_credentials",
                                        {"Content-Type": "application/x-www-form-urlencoded",
                                         "Authorization": f"Basic {basic}"})
        data = json.loads(body or b"{}")
        if status != 200:
            raise HubError(f"sign-in failed ({status}): {data.get('error_description') or data}")
        self._token, self._expires = data["access_token"], time.time() + float(data["expires_in"])
        return self._token

    def auth_headers(self) -> dict:
        return {"Authorization": f"Bearer {self.token()}"}

    def registry(self) -> dict:
        status, _, body = self._request("GET", "/registry", headers=self.auth_headers())
        if status != 200:
            raise HubError(f"registry failed ({status}): {body[:200]!r}")
        return json.loads(body)

    def session(self, server: str | None = None) -> "MCPSession":
        """One server (``/mcp/<server>``), or the combined endpoint (``/mcp``) when server is None."""
        return MCPSession(self, f"/mcp/{server}" if server else "/mcp")


class MCPSession:
    def __init__(self, hub: HubClient, path: str):
        self.hub, self.path = hub, path
        self.ids = itertools.count(1)
        self.server_info: dict = {}
        self.protocol_version = PROTOCOL_VERSION

    def _post(self, payload: dict):
        headers = {"Content-Type": "application/json", "Accept": "application/json, text/event-stream",
                   **self.hub.auth_headers()}
        if self.server_info:
            headers["MCP-Protocol-Version"] = self.protocol_version
        status, resp_headers, body = self.hub._request("POST", self.path, json.dumps(payload).encode(), headers)
        if status == 202:
            return None
        if status != 200:
            raise HubError(f"{self.path} answered HTTP {status}: {body[:300].decode('utf-8', 'replace')}")
        if "text/event-stream" in (resp_headers.get("Content-Type") or ""):
            # Some servers answer with a short event stream; the reply is the last "data:" event.
            events = [line[5:].strip() for line in body.decode("utf-8").splitlines() if line.startswith("data:")]
            body = events[-1].encode() if events else b"{}"
        return json.loads(body)

    def request(self, method: str, params: dict | None = None):
        reply = self._post({"jsonrpc": "2.0", "id": next(self.ids), "method": method, "params": params or {}})
        if "error" in reply:
            raise HubError(f"{method}: {reply['error'].get('message')}")
        return reply["result"]

    def initialize(self) -> dict:
        result = self.request("initialize", {"protocolVersion": PROTOCOL_VERSION, "capabilities": {},
                                             "clientInfo": {"name": "mcphub-client", "version": "1.0.0"}})
        self.server_info, self.protocol_version = result.get("serverInfo", {}), result["protocolVersion"]
        self._post({"jsonrpc": "2.0", "method": "notifications/initialized"})
        return result

    def _ready(self):
        if not self.server_info:
            self.initialize()

    def list_tools(self) -> list[dict]:
        self._ready()
        return self.request("tools/list")["tools"]

    def call_tool(self, name: str, arguments: dict | None = None):
        """Return the tool's structured result (a dict). Raise ToolCallError if the tool reports an error."""
        self._ready()
        result = self.request("tools/call", {"name": name, "arguments": arguments or {}})
        text = " ".join(c.get("text", "") for c in result.get("content", []) if c.get("type") == "text")
        if result.get("isError"):
            raise ToolCallError(text or f"{name} failed")
        return result.get("structuredContent") or {"text": text}

    def list_resources(self) -> list[dict]:
        self._ready()
        return self.request("resources/list")["resources"]

    def read_resource(self, uri: str) -> str:
        self._ready()
        return self.request("resources/read", {"uri": uri})["contents"][0].get("text", "")
