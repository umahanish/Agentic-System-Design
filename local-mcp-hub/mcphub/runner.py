"""Starts one MCP server process: loads its module, checks the gateway's assertion, serves HTTP."""
from __future__ import annotations

import importlib
from http.server import ThreadingHTTPServer

from .auth import AuthError, KeyStore, verify_assertion
from .config import HubConfig
from .protocol import CallContext, make_backend_handler, run_http


def build_server(cfg: HubConfig, name: str):
    sc = cfg.servers[name]
    module = importlib.import_module(sc.module)
    return module.build(sc.data_dir(cfg.hub_dir), cfg)


def serve_backend(cfg: HubConfig, name: str) -> None:
    if name not in cfg.servers:
        raise SystemExit(f"no server called {name!r} in {cfg.path}. Known: {', '.join(cfg.servers)}")
    server = build_server(cfg, name)
    store = KeyStore.load(cfg.home)

    def authenticate(headers) -> CallContext:
        token = headers.get("X-Hub-Assertion")
        if not token:
            raise AuthError("no gateway assertion")
        identity = verify_assertion(store.internal_key, token, name)
        return CallContext(identity.client, identity.scopes, headers.get("X-Request-Id", ""))

    httpd = ThreadingHTTPServer((cfg.host, cfg.servers[name].port), make_backend_handler(server, authenticate))
    run_http(httpd, f"MCP server '{name}'")
