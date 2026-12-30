#!/usr/bin/env python3
"""Run the local MCP hub: every MCP server and the gateway as plain processes, no Docker.

    python hub.py init            make keys and one secret per app (once)
    python hub.py start           start everything in the background
    python hub.py status          health of every server and the gateway
    python hub.py stop            stop everything
    python hub.py run             run in this window instead (Ctrl+C stops it)
    python hub.py serve sast      run one component in the foreground (for Windows services or systemd)
    python hub.py connect         print the settings for Claude Code, Claude Desktop and your apps
    python hub.py token release-gate      print a 15-minute token, to try the API by hand
    python hub.py rotate claude-code      replace a client's secret or API key
    python hub.py logs gateway    show the last lines of a log
    python hub.py doctor          check Python, ports, keys and proxy settings

The supervisor (run/start) restarts a server that crashes or stops answering, with a
growing pause between tries, the same job a Windows service manager or systemd does
on the company's servers. Works on Windows, Linux and macOS with Python 3.11 or newer.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

HUB_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(HUB_DIR))

from mcphub import config as hubconfig            # noqa: E402  (needs the path above)
from mcphub.auth import KeyStore, read_credential, write_credential   # noqa: E402

IS_WINDOWS = os.name == "nt"
NO_PROXY = urllib.request.build_opener(urllib.request.ProxyHandler({}))
GATEWAY = "gateway"


# ---------------------------------------------------------------- small helpers

def load_cfg(args) -> hubconfig.HubConfig:
    return hubconfig.load(getattr(args, "config", None))


def components(cfg) -> list[str]:
    return [*cfg.servers, GATEWAY]


def port_of(cfg, name: str) -> int:
    return cfg.gateway_port if name == GATEWAY else cfg.servers[name].port


def health_url(cfg, name: str) -> str:
    if name == GATEWAY:
        return f"{cfg.gateway_url}/healthz"
    return f"{cfg.server_url(name)}/healthz"


def healthy(cfg, name: str, timeout: float = 2.0) -> bool:
    try:
        context = None
        if cfg.tls_cert and name == GATEWAY:
            import ssl
            context = ssl.create_default_context()   # the system store (Windows trusts mkcert's root)
            for extra in filter(None, (os.environ.get("HUB_CA_FILE"), cfg.tls_cert)):
                try:
                    context.load_verify_locations(extra)   # a self-signed cert trusts itself
                except (OSError, ssl.SSLError):
                    pass
        opener = NO_PROXY if context is None else urllib.request.build_opener(
            urllib.request.ProxyHandler({}), urllib.request.HTTPSHandler(context=context))
        with opener.open(health_url(cfg, name), timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def port_free(host: str, port: int) -> bool:
    with socket.socket(socket.AF_INET6 if ":" in host else socket.AF_INET) as sock:
        try:
            sock.bind((host, port))
            return True
        except OSError:
            return False


def pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if IS_WINDOWS:
        import ctypes
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(0x1000, False, pid)   # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return False
        code = ctypes.c_ulong()
        kernel32.GetExitCodeProcess(handle, ctypes.byref(code))
        kernel32.CloseHandle(handle)
        return code.value == 259   # STILL_ACTIVE
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def kill_pid(pid: int) -> None:
    if not pid_alive(pid):
        return
    if IS_WINDOWS:
        subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True)
    else:
        try:
            os.kill(pid, signal.SIGTERM)
        except OSError:
            pass


def run_dir(cfg) -> Path:
    path = cfg.home / "run"
    path.mkdir(parents=True, exist_ok=True)
    return path


def state_file(cfg) -> Path:
    return run_dir(cfg) / "supervisor.json"


def read_state(cfg) -> dict:
    try:
        return json.loads(state_file(cfg).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}


def child_env(cfg) -> dict:
    env = dict(os.environ, HUB_CONFIG=str(cfg.path), PYTHONUNBUFFERED="1", PYTHONIOENCODING="utf-8")
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(HUB_DIR), env.get("PYTHONPATH", "")]))
    return env


# ---------------------------------------------------------------- the supervisor

class Child:
    def __init__(self, name: str):
        self.name = name
        self.proc: subprocess.Popen | None = None
        self.started = 0.0
        self.restarts = 0
        self.backoff = 1.0
        self.next_start = 0.0
        self.health_failures = 0
        self.last_health = 0.0


class Supervisor:
    def __init__(self, cfg, only: list[str] | None = None):
        self.cfg = cfg
        self.names = [n for n in components(cfg) if not only or n in only]
        self.children = {n: Child(n) for n in self.names}
        self.stop = threading.Event()
        self.logs = cfg.home / "logs"
        self.logs.mkdir(parents=True, exist_ok=True)

    def say(self, text: str) -> None:
        print(f"{time.strftime('%H:%M:%S')} supervisor: {text}", flush=True)

    def spawn(self, child: Child) -> None:
        log = open(self.logs / f"{child.name}.log", "a", encoding="utf-8")
        log.write(f"\n--- {time.strftime('%Y-%m-%d %H:%M:%S')} starting {child.name} ---\n")
        log.flush()
        flags = 0
        if IS_WINDOWS:   # no console window per server, and its own process group
            flags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
        child.proc = subprocess.Popen([sys.executable, str(HUB_DIR / "hub.py"), "serve", child.name],
                                      cwd=HUB_DIR, env=child_env(self.cfg), stdout=log, stderr=subprocess.STDOUT,
                                      stdin=subprocess.DEVNULL, creationflags=flags)
        log.close()
        child.started, child.health_failures, child.last_health = time.monotonic(), 0, time.monotonic()
        self.save_state()

    def save_state(self) -> None:
        state = {"pid": os.getpid(), "started": time.strftime("%Y-%m-%d %H:%M:%S"), "config": str(self.cfg.path),
                 "children": {n: {"pid": c.proc.pid if c.proc else None, "port": port_of(self.cfg, n),
                                  "restarts": c.restarts} for n, c in self.children.items()}}
        tmp = state_file(self.cfg).with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        os.replace(tmp, state_file(self.cfg))

    def wait_healthy(self, name: str, seconds: float = 20.0) -> bool:
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline and not self.stop.is_set():
            if healthy(self.cfg, name, 1.0):
                return True
            if self.children[name].proc and self.children[name].proc.poll() is not None:
                return False
            time.sleep(0.2)
        return False

    def check_ports(self) -> None:
        busy = [f"{n} (port {port_of(self.cfg, n)})" for n in self.names
                if not port_free(self.cfg.host, port_of(self.cfg, n))]
        if busy:
            raise SystemExit("These ports are in use: " + ", ".join(busy) +
                             ". Is the hub already running? Try: python hub.py status. "
                             "Or change the port in hub.toml.")

    def run(self) -> int:
        KeyStore.load(self.cfg.home)   # fails early, with the fix, if 'init' was never run
        self.check_ports()
        stop_file = run_dir(self.cfg) / "stop"
        stop_file.unlink(missing_ok=True)
        for sig_name in ("SIGINT", "SIGTERM", "SIGBREAK"):
            if hasattr(signal, sig_name):
                try:
                    signal.signal(getattr(signal, sig_name), lambda *_: self.stop.set())
                except (ValueError, OSError):
                    pass
        # Servers first, the gateway last, so the gateway finds every server on its first look.
        for name in self.names:
            self.spawn(self.children[name])
            ok = self.wait_healthy(name)
            self.say(f"{name} {'up' if ok else 'NOT healthy yet'} on port {port_of(self.cfg, name)}"
                     f" (pid {self.children[name].proc.pid})")
        self.say(f"hub running. Gateway: {self.cfg.gateway_url}  Stop: python hub.py stop (or Ctrl+C)")
        try:
            while not self.stop.is_set():
                if stop_file.exists():
                    self.say("stop requested")
                    break
                self.watch()
                self.stop.wait(1.0)
        except KeyboardInterrupt:
            pass
        self.shutdown()
        stop_file.unlink(missing_ok=True)
        state_file(self.cfg).unlink(missing_ok=True)
        return 0

    def watch(self) -> None:
        now = time.monotonic()
        for child in self.children.values():
            proc = child.proc
            if proc is not None and proc.poll() is not None:
                child.proc = None
                child.next_start = now + child.backoff
                self.say(f"{child.name} exited with code {proc.returncode}; restarting in {child.backoff:.0f}s "
                         f"(see .hub/logs/{child.name}.log)")
                child.backoff = min(child.backoff * 2, 30.0)
                self.save_state()
            elif proc is None and now >= child.next_start:
                child.restarts += 1
                self.spawn(child)
                self.say(f"{child.name} restarted (restart #{child.restarts}, pid {child.proc.pid})")
            elif proc is not None and now - child.last_health >= 10:
                child.last_health = now
                if healthy(self.cfg, child.name, 3.0):
                    child.health_failures = 0
                    if now - child.started > 60:
                        child.backoff = 1.0   # stable for a minute: forget earlier crashes
                else:
                    child.health_failures += 1
                    if child.health_failures >= 3:   # running but not answering: a hung process
                        self.say(f"{child.name} failed 3 health checks; restarting it")
                        self.terminate(child)

    def terminate(self, child: Child) -> None:
        if child.proc and child.proc.poll() is None:
            child.proc.terminate()
            try:
                child.proc.wait(5)
            except subprocess.TimeoutExpired:
                child.proc.kill()

    def shutdown(self) -> None:
        for name in reversed(self.names):   # gateway first, so no new calls arrive
            child = self.children[name]
            if child.proc and child.proc.poll() is None:
                self.terminate(child)
                self.say(f"{name} stopped")


# ---------------------------------------------------------------- commands

def cmd_init(args) -> int:
    cfg = load_cfg(args)
    keys = cfg.home / "keys.json"
    if keys.exists() and not args.force:
        store = KeyStore.load(cfg.home)
        print(f"Keys already exist in {cfg.home}. Adding secrets only for new clients.")
    else:
        store = KeyStore.create(cfg.home)
        print(f"Made new keys in {keys}")
    made = []
    for name, client in cfg.clients.items():
        if args.force or name not in store.secret_hashes or read_credential(cfg.home, name) is None:
            write_credential(cfg.home, name, store.new_secret(name, client.type))
            made.append(name)
    for name, client in cfg.clients.items():
        kind = "API key" if client.type == "api_key" else "client secret"
        flag = "new" if name in made else "kept"
        print(f"  {name:16} {kind:14} {flag:5} scopes: {' '.join(client.scopes)}")
    print(f"\nSecrets are in {cfg.home / 'credentials'} (only you can read them; never commit this folder).")
    print("Next: python hub.py start   then   python hub.py connect")
    return 0


def cmd_run(args) -> int:
    cfg = load_cfg(args)
    only = args.only.split(",") if args.only else None
    return Supervisor(cfg, only).run()


def cmd_serve(args) -> int:
    cfg = load_cfg(args)
    if args.name == GATEWAY:
        from mcphub.gateway import serve_gateway
        serve_gateway(cfg)
    else:
        from mcphub.runner import serve_backend
        serve_backend(cfg, args.name)
    return 0


def cmd_start(args) -> int:
    cfg = load_cfg(args)
    state = read_state(cfg)
    if state and pid_alive(int(state.get("pid", 0))):
        print(f"The hub is already running (supervisor pid {state['pid']}).")
        return cmd_status(args)
    KeyStore.load(cfg.home)
    Supervisor(cfg).check_ports()
    log = open(_mkdir(cfg.home / "logs") / "supervisor.log", "a", encoding="utf-8")
    python = sys.executable
    kwargs = {}
    if IS_WINDOWS:
        windowless = Path(python).with_name("pythonw.exe")
        python = str(windowless) if windowless.exists() else python
        kwargs["creationflags"] = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    cmd = [python, str(HUB_DIR / "hub.py"), "run"]   # child_env passes the config path on
    subprocess.Popen(cmd, cwd=HUB_DIR, env=child_env(cfg), stdout=log, stderr=subprocess.STDOUT,
                     stdin=subprocess.DEVNULL, close_fds=True, **kwargs)
    log.close()
    print("Starting the hub in the background", end="", flush=True)
    deadline = time.monotonic() + 45
    while time.monotonic() < deadline:
        if healthy(cfg, GATEWAY, 1.0):
            print(" done.\n")
            return cmd_status(args)
        print(".", end="", flush=True)
        time.sleep(0.5)
    print(f"\nThe gateway did not answer in time. Look at: python hub.py logs supervisor")
    return 1


def _mkdir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def cmd_stop(args) -> int:
    cfg = load_cfg(args)
    state = read_state(cfg)
    if not state or not pid_alive(int(state.get("pid", 0))):
        print("The hub is not running.")
        state_file(cfg).unlink(missing_ok=True)
        return 0
    (run_dir(cfg) / "stop").write_text("stop", encoding="utf-8")
    deadline = time.monotonic() + 20
    while time.monotonic() < deadline and pid_alive(int(state["pid"])):
        time.sleep(0.3)
    if pid_alive(int(state["pid"])):   # the supervisor did not answer: stop everything by hand
        for info in state.get("children", {}).values():
            kill_pid(int(info.get("pid") or 0))
        kill_pid(int(state["pid"]))
        state_file(cfg).unlink(missing_ok=True)
        print("The supervisor did not stop by itself, so its processes were ended.")
    else:
        print("The hub stopped.")
    return 0


def cmd_status(args) -> int:
    cfg = load_cfg(args)
    state = read_state(cfg)
    running = bool(state) and pid_alive(int(state.get("pid", 0)))
    print(f"Supervisor: {'running, pid ' + str(state['pid']) if running else 'not running'}")
    print(f"{'component':12} {'port':>5}  {'pid':>7}  {'restarts':>8}  health")
    all_ok = True
    for name in components(cfg):
        info = state.get("children", {}).get(name, {}) if running else {}
        ok = healthy(cfg, name)
        all_ok &= ok
        print(f"{name:12} {port_of(cfg, name):>5}  {str(info.get('pid') or '-'):>7}  "
              f"{str(info.get('restarts', '-')):>8}  {'up' if ok else 'DOWN'}")
    print(f"\nGateway: {cfg.gateway_url}   registry: {cfg.gateway_url}/registry   combined MCP: {cfg.gateway_url}/mcp")
    return 0 if all_ok else 1


def cmd_token(args) -> int:
    cfg = load_cfg(args)
    from mcphub.client import HubClient, HubError
    client = cfg.clients.get(args.client)
    if client is None:
        print(f"No client {args.client!r} in {cfg.path}")
        return 1
    secret = read_credential(cfg.home, args.client)
    if client.type == "api_key":
        print("This client uses an API key, which is its token. It is in " +
              str(cfg.home / "credentials" / f"{args.client}.txt"))
        return 0
    try:
        print(HubClient(cfg.gateway_url, args.client, secret or "").token())
    except HubError as exc:
        print(exc)
        return 1
    return 0


def cmd_rotate(args) -> int:
    cfg = load_cfg(args)
    client = cfg.clients.get(args.client)
    if client is None:
        print(f"No client {args.client!r} in {cfg.path}")
        return 1
    store = KeyStore.load(cfg.home)
    path = write_credential(cfg.home, args.client, store.new_secret(args.client, client.type))
    print(f"New secret for {args.client} written to {path}. The old one stopped working.")
    if client.type == "api_key":
        print("Update the AI client that uses it (see: python hub.py connect).")
    return 0


def cmd_logs(args) -> int:
    cfg = load_cfg(args)
    name = "audit.jsonl" if args.name == "audit" else f"{args.name}.log"
    path = cfg.home / "logs" / name
    if not path.exists():
        print(f"No log at {path}")
        return 1
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    print("\n".join(lines[-args.lines:]))
    return 0


def cmd_connect(args) -> int:
    cfg = load_cfg(args)
    url = cfg.gateway_url
    key_file = cfg.home / "credentials" / "claude-code.txt"
    print(f"""Settings to reach the hub at {url}

1) Claude Code (any terminal). Put the API key in an environment variable, then add the hub:

   PowerShell:
     $env:LOCAL_HUB_API_KEY = Get-Content "{key_file}"
     claude mcp add --transport http local-hub {url}/mcp --header "Authorization: Bearer $env:LOCAL_HUB_API_KEY"

   bash:
     export LOCAL_HUB_API_KEY="$(cat '{key_file}')"
     claude mcp add --transport http local-hub {url}/mcp --header "Authorization: Bearer $LOCAL_HUB_API_KEY"

   Or keep the key out of Claude Code's settings: copy clients/claude-code.mcp.json to .mcp.json in a
   project folder. It reads ${{LOCAL_HUB_API_KEY}} from the environment when Claude Code starts.
   Check:  claude mcp list   (local-hub should say Connected)

2) Claude Desktop: see clients/claude-desktop-config.json (uses the mcp-remote bridge from npm).

3) Your own apps: client id and secret, then POST {url}/oauth/token (client credentials).
   Python: from mcphub.client import HubClient; HubClient.from_env("release-gate")
   Or set HUB_URL, HUB_CLIENT_ID and HUB_CLIENT_SECRET. Examples are in apps/.

One server only: {url}/mcp/<name> with <name> one of: {', '.join(cfg.servers)}
""")
    return 0


def cmd_doctor(args) -> int:
    problems = 0

    def report(ok: bool, text: str, fix: str = "") -> None:
        nonlocal problems
        problems += 0 if ok else 1
        print(f"{'OK  ' if ok else 'FIX '} {text}" + ("" if ok or not fix else f"\n      -> {fix}"))

    report(sys.version_info >= (3, 11), f"Python {sys.version.split()[0]} ({sys.executable})",
           "install Python 3.11 or newer from python.org")
    try:
        cfg = load_cfg(args)
        report(True, f"config {cfg.path}: {len(cfg.servers)} servers, {len(cfg.clients)} clients")
    except Exception as exc:
        report(False, f"config: {exc}", "fix hub.toml")
        return 1
    report((cfg.home / "keys.json").exists(), f"keys in {cfg.home}", "python hub.py init")
    state = read_state(cfg)
    running = bool(state) and pid_alive(int(state.get("pid", 0)))
    for name in components(cfg):
        port = port_of(cfg, name)
        if running:
            report(healthy(cfg, name), f"{name} answering on port {port}", f"python hub.py logs {name}")
        else:
            report(port_free(cfg.host, port), f"port {port} free for {name}",
                   f"another program uses port {port}; change it in hub.toml")
    report(cfg.host in ("127.0.0.1", "localhost", "::1"), f"listening on {cfg.host} only",
           "set host = \"127.0.0.1\" in hub.toml unless you mean to share the hub with your network")
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("HTTP_PROXY") or os.environ.get("https_proxy")
    no_proxy = (os.environ.get("NO_PROXY") or os.environ.get("no_proxy") or "").lower()
    report(not proxy or "127.0.0.1" in no_proxy or "localhost" in no_proxy,
           "proxy settings leave localhost alone" if not proxy else f"proxy is set ({proxy})",
           "set NO_PROXY=127.0.0.1,localhost so Claude Code and other tools reach the hub directly")
    print(f"\n{'All good.' if not problems else str(problems) + ' thing(s) to fix.'}")
    return 1 if problems else 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Local MCP hub: MCP servers as plain processes behind a gateway.")
    parser.add_argument("--config", help="path to hub.toml (default: hub.toml next to this file, or $HUB_CONFIG)")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("init", help="make keys and client secrets")
    p.add_argument("--force", action="store_true", help="replace every key and secret")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("run", help="run everything in this window")
    p.add_argument("--only", help="comma-separated components, for example sast,gateway")
    p.set_defaults(fn=cmd_run)
    p = sub.add_parser("serve", help="run one component (a server name, or gateway)")
    p.add_argument("name")
    p.set_defaults(fn=cmd_serve)
    for name, fn, text in (("start", cmd_start, "start in the background"), ("stop", cmd_stop, "stop"),
                           ("status", cmd_status, "show health"), ("connect", cmd_connect, "print client settings"),
                           ("doctor", cmd_doctor, "check the set-up")):
        sub.add_parser(name, help=text).set_defaults(fn=fn)
    p = sub.add_parser("token", help="print a token for a client")
    p.add_argument("client")
    p.set_defaults(fn=cmd_token)
    p = sub.add_parser("rotate", help="replace a client's secret")
    p.add_argument("client")
    p.set_defaults(fn=cmd_rotate)
    p = sub.add_parser("logs", help="show a log: supervisor, gateway, a server name, or audit")
    p.add_argument("name", nargs="?", default="supervisor")
    p.add_argument("-n", "--lines", type=int, default=40)
    p.set_defaults(fn=cmd_logs)
    args = parser.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
