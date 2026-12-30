# The same design on Linux

Nothing in the code is Windows-only. On Linux (or macOS) the commands are the same with `python3` and forward slashes:

```bash
cd ~/agentic-system-design/local-mcp-hub
python3 hub.py init && python3 hub.py start && python3 hub.py status
python3 apps/release_gate.py orders-api 2.4.1
python3 hub.py stop
```

## Windows to Linux, piece by piece

| On Windows | On Linux |
|---|---|
| `python hub.py start` (detached, no window) | the same; the supervisor starts in its own session |
| Task Scheduler task at sign-in | `systemctl --user` unit: `linux/systemd/user/local-mcp-hub.service` |
| One WinSW service for the hub | the same user unit, or a system unit that runs `hub.py run` |
| One WinSW service per MCP server | `linux/systemd/mcp-hub-server@.service`, one instance per server |
| `icacls` rights for LocalService on `.hub` | `chown -R mcphub: .hub` and `chmod 700 .hub` |
| `taskkill` | `systemctl stop`, or `kill` |
| Windows Defender Firewall | nftables or ufw; with loopback binding nothing needs opening |
| Event Viewer, `.hub\logs` | `journalctl -u 'mcp-hub-*'`, `.hub/logs` |

## A Linux laptop: one user unit

```bash
mkdir -p ~/.config/systemd/user
cp linux/systemd/user/local-mcp-hub.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now local-mcp-hub
systemctl --user status local-mcp-hub
```

The unit expects the folder at `~/local-mcp-hub`; change the two paths in it if yours is elsewhere.

## A Linux server: one unit per MCP server, like the company

```bash
sudo useradd --system --home /opt/local-mcp-hub --shell /usr/sbin/nologin mcphub
sudo cp -r local-mcp-hub /opt/local-mcp-hub
sudo -u mcphub python3 /opt/local-mcp-hub/hub.py init
sudo cp linux/systemd/*.service linux/systemd/*.target /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now mcp-hub.target
systemctl list-units 'mcp-hub-*'
```

Each server is its own unit (`mcp-hub-server@sast`, `@dast`, `@nexus`, `@kb`) and the gateway is `mcp-hub-gateway`. You can restart or upgrade one without touching the others, and `mcp-hub.target` starts or stops them all. The units add hardening that Windows services do not have by default: a read-only file system except `.hub`, no new privileges, and `IPAddressAllow=localhost` so a server cannot call out to the network.

Do not run the supervisor (`hub.py run` or the user unit) at the same time as these units: they want the same ports.

## Opening it to other machines

On a shared server the gateway must be reachable by other hosts, but the servers must not:

1. Keep `host = "127.0.0.1"` for the servers, and put the gateway behind a reverse proxy (nginx, HAProxy or the platform's API gateway) that terminates TLS on the network interface.
2. Or run the gateway with TLS (see [security](security.md)) and bind only the gateway to the network address. This needs a small code change: today one `host` applies to every component, on purpose, so a laptop cannot be opened by mistake.
3. Replace the built-in token endpoint with the company identity provider.
