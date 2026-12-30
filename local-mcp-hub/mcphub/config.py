"""Reads hub.toml: which servers run, on which ports, and which apps may call them.

Set HUB_CONFIG to use another file (the tests do this to pick free ports).
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

if sys.version_info < (3, 11):   # tomllib arrived in Python 3.11
    sys.exit("The local MCP hub needs Python 3.11 or newer. Check with: python --version")
import tomllib

HUB_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG = HUB_DIR / "hub.toml"
CLIENT_TYPES = ("client_credentials", "api_key")


@dataclass
class ServerConfig:
    name: str
    module: str
    port: int
    title: str = ""
    description: str = ""
    owner: str = ""
    tags: list = field(default_factory=list)
    data: str = ""

    def data_dir(self, hub_dir: Path) -> Path:
        path = Path(self.data)
        return path if path.is_absolute() else hub_dir / path


@dataclass
class ClientConfig:
    name: str
    type: str
    scopes: list
    description: str = ""
    rate_limit_per_minute: int = 0   # 0 means "use the gateway default"


@dataclass
class HubConfig:
    path: Path
    host: str
    gateway_port: int
    home: Path
    token_ttl_seconds: int
    rate_limit_per_minute: int
    catalog_refresh_seconds: int
    backend_timeout_seconds: float
    tls_cert: str
    tls_key: str
    servers: dict
    clients: dict

    @property
    def scheme(self) -> str:
        return "https" if self.tls_cert else "http"

    @property
    def gateway_url(self) -> str:
        host = "localhost" if self.tls_cert and self.host == "127.0.0.1" else self.host
        return f"{self.scheme}://{host}:{self.gateway_port}"

    def server_url(self, name: str) -> str:
        return f"http://{self.host}:{self.servers[name].port}"

    @property
    def hub_dir(self) -> Path:
        return self.path.parent


def _resolve(base: Path, value: str) -> Path:
    path = Path(os.path.expandvars(os.path.expanduser(value)))
    return path if path.is_absolute() else (base / path).resolve()


def load(path: str | os.PathLike | None = None) -> HubConfig:
    path = Path(path or os.environ.get("HUB_CONFIG") or DEFAULT_CONFIG).resolve()
    with open(path, "rb") as fh:
        raw = tomllib.load(fh)
    hub = raw.get("hub", {})
    gateway = raw.get("gateway", {})
    host = hub.get("host", "127.0.0.1")
    if host not in ("127.0.0.1", "localhost", "::1"):
        # Allowed, but say it loudly: anything else opens the servers to your network.
        print(f"WARNING: hub.host is {host!r}; the hub is reachable from other machines.", file=sys.stderr)
    servers = {}
    for name, s in raw.get("servers", {}).items():
        if not name.replace("-", "").isalnum() or "__" in name:
            raise ValueError(f"server name {name!r}: use letters, digits and single hyphens")
        servers[name] = ServerConfig(name=name, module=s["module"], port=int(s["port"]),
                                     title=s.get("title", name), description=s.get("description", ""),
                                     owner=s.get("owner", ""), tags=list(s.get("tags", [])),
                                     data=s.get("data", ""))
    clients = {}
    for name, c in raw.get("clients", {}).items():
        kind = c.get("type", "client_credentials")
        if kind not in CLIENT_TYPES:
            raise ValueError(f"client {name!r}: type must be one of {CLIENT_TYPES}")
        clients[name] = ClientConfig(name=name, type=kind, scopes=list(c.get("scopes", [])),
                                     description=c.get("description", ""),
                                     rate_limit_per_minute=int(c.get("rate_limit_per_minute", 0)))
    ports = [int(hub.get("gateway_port", 8800))] + [s.port for s in servers.values()]
    if len(set(ports)) != len(ports):
        raise ValueError(f"two components share a port in {path}: {ports}")
    return HubConfig(
        path=path, host=host, gateway_port=ports[0],
        home=_resolve(path.parent, hub.get("home", ".hub")),
        token_ttl_seconds=int(hub.get("token_ttl_seconds", 900)),
        rate_limit_per_minute=int(gateway.get("rate_limit_per_minute", 120)),
        catalog_refresh_seconds=int(gateway.get("catalog_refresh_seconds", 30)),
        backend_timeout_seconds=float(gateway.get("backend_timeout_seconds", 30)),
        tls_cert=str(_resolve(path.parent, gateway["tls_cert"])) if gateway.get("tls_cert") else "",
        tls_key=str(_resolve(path.parent, gateway["tls_key"])) if gateway.get("tls_key") else "",
        servers=servers, clients=clients)
