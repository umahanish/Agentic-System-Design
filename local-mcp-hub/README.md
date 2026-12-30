# Local MCP hub: a shared MCP platform on your laptop, with no Docker

Many companies run **shared MCP servers** on Windows and Linux servers. A platform team owns them; application teams and AI applications call their endpoints. Typical servers wrap the DevOps tools every team needs: code scan results (SAST), web scan results (DAST), the artifact repository (Nexus) and the DevOps knowledge base.

This folder builds the same set-up on **one Windows laptop**, as plain Python processes:

- four **MCP servers** over Streamable HTTP, each its own process on its own port, like four services on a server;
- a **gateway** in front, the one door every app uses: sign-in, a registry of servers, scopes per tool, rate limits and an audit log;
- a **supervisor** that starts everything, restarts a server that crashes, and stops it all with one command (plus Task Scheduler, Windows service and systemd set-ups);
- **sample apps** that consume the endpoints: a release gate (an ordinary app), an AI assistant (an AI app), a Node.js client, PowerShell calls, and Claude Code or Claude Desktop as the AI client.

Everything uses the Python standard library only. Nothing to install, no API key, and it runs offline: the servers read sample files in the formats the real tools write (SARIF, OWASP ZAP JSON, Nexus search results, markdown runbooks), so you can drop in real scanner output later.

```mermaid
flowchart LR
    subgraph apps["Apps on your laptop"]
        RG["release_gate.py<br/>(service account)"]
        AI["ai_assistant.py<br/>(AI app)"]
        CC["Claude Code /<br/>Claude Desktop<br/>(API key)"]
        NODE["Node.js, PowerShell,<br/>any HTTP client"]
    end
    subgraph hub["Local MCP hub (127.0.0.1 only)"]
        GW["Gateway :8800<br/>/oauth/token  /registry<br/>/mcp  /mcp/&lt;server&gt;<br/>scopes, rate limit, audit"]
        S1["sast :8811<br/>SARIF files"]
        S2["dast :8812<br/>ZAP reports"]
        S3["nexus :8813<br/>artifacts, policy"]
        S4["kb :8814<br/>runbooks"]
        SUP(["supervisor<br/>hub.py run"])
    end
    RG & AI & CC & NODE -- "Bearer token or API key" --> GW
    GW -- "60 s signed assertion<br/>(never the app's token)" --> S1 & S2 & S3 & S4
    SUP -. "starts, watches, restarts" .-> GW & S1 & S2 & S3 & S4
```

## Quick start on Windows

You need Python 3.11 or newer from python.org (tick "Add python.exe to PATH"). In PowerShell:

```powershell
cd C:\AI-Training\agentic-system-design\local-mcp-hub
python hub.py init        # keys, and one secret per app, in .hub\ (private to you)
python hub.py start       # starts 4 servers and the gateway in the background
python hub.py status      # every line should say "up"
python apps\release_gate.py orders-api 2.4.1       # BLOCKED, with a runbook for each blocker
python apps\release_gate.py customer-portal 1.8.0  # PASSED, with warnings
python hub.py connect     # prints the Claude Code and Claude Desktop settings
python hub.py stop
```

The full walk-through, with Claude Code, start at sign-in and running as a Windows service, is in **[Windows setup](docs/windows-setup.md)**. Then do the **[labs](LAB.md)**.

## What is in this folder

| Path | What it is |
|---|---|
| `hub.py` | The command line: `init`, `start`, `stop`, `status`, `run`, `serve`, `connect`, `token`, `rotate`, `logs`, `doctor` |
| `hub.toml` | Which servers run on which ports, and which clients may call them with which scopes |
| `mcphub/protocol.py` | A small MCP server over Streamable HTTP (about 300 lines), so every part of the protocol is visible |
| `mcphub/gateway.py` | The gateway: sign-in, registry, routing, scopes, rate limits, audit log |
| `mcphub/auth.py` | Tokens (JWT, HS256), API keys, scopes and the gateway-to-server assertion |
| `mcphub/servers/` | The four MCP servers: `sast`, `dast`, `nexus`, `kb` |
| `mcphub/client.py` | A small MCP client your own Python apps can import |
| `data/` | Sample scan results, artifacts and runbooks (all fictional) |
| `apps/` | Sample consumers: release gate, AI assistant, Node.js, PowerShell, the official MCP SDK |
| `clients/` | Settings files for Claude Code and Claude Desktop |
| `windows/` | Task Scheduler scripts and WinSW Windows service files |
| `linux/` | systemd units: one per server, as on a Linux server, or one for your user |
| `docs/` | [Windows setup](docs/windows-setup.md), [architecture](docs/architecture.md), [security](docs/security.md), [Linux](docs/linux.md) |
| `tests/` | End-to-end tests that start the real hub on free ports |

## The servers and their tools

| Server | Reads | Tools | Scope |
|---|---|---|---|
| `sast` | SARIF 2.1.0 files (Semgrep, Bandit, CodeQL and others) | `list_projects`, `get_findings`, `get_finding`, `quality_gate` | `sast:read` |
| `dast` | OWASP ZAP JSON reports | `list_scans`, `get_alerts`, `get_alert` | `dast:read` |
| `nexus` | Nexus REST search format, plus advisories | `list_repositories`, `search_components`, `get_component`, `latest_version`, `check_policy` | `nexus:read` |
| `kb` | Markdown runbooks (BM25 keyword search); every article is also an MCP resource | `search_kb`, `get_article`; `propose_article` writes a draft | `kb:read`; `kb:write` |

## Endpoints (all on the gateway, `http://127.0.0.1:8800`)

| Endpoint | Who uses it | What it does |
|---|---|---|
| `POST /oauth/token` | apps | OAuth 2.0 client credentials: client id and secret in, a 15-minute token out |
| `GET /registry` | apps, people | The catalogue: servers, owners, health, endpoints and the tools *you* may call |
| `POST /mcp/<server>` | apps that want one server | That server's MCP endpoint, through the gateway |
| `POST /mcp` | AI clients that take one URL | One MCP server made of every tool you may use, named `<server>__<tool>` |
| `GET /healthz` | the supervisor, monitoring | Is the gateway up, and which servers it can see |

## Clients and scopes (in `hub.toml`)

| Client | Kind | Scopes |
|---|---|---|
| `release-gate` | app (client credentials) | read on all four servers |
| `ai-assistant` | app (client credentials) | read on all four servers |
| `kb-editor` | app (client credentials) | `kb:read`, `kb:write` only |
| `claude-code` | AI client (API key) | read on all four servers, 60 calls a minute |

## How the company platform maps to this laptop

| On the shared platform | Here |
|---|---|
| MCP servers as Windows services or systemd units on servers | One process per server: `hub.py serve <name>`, run by the supervisor, Task Scheduler, WinSW or systemd |
| API gateway or MCP gateway in front | `mcphub/gateway.py` on port 8800 |
| Identity provider issuing tokens to service accounts | `/oauth/token` (client credentials) |
| Personal access tokens or API keys for tools | `api_key` clients, rotated with `hub.py rotate` |
| Network rules so only the gateway reaches the servers | Servers on 127.0.0.1, and they accept only the gateway's signed assertion |
| Service catalogue or developer portal | `GET /registry` |
| Central logging | `.hub/logs/*.log` and `.hub/logs/audit.jsonl` |

More, with the design decisions and their trade-offs: **[architecture](docs/architecture.md)**.

## Check it

```powershell
python run_all_checks.py
```

It compiles every file, runs 34 end-to-end tests (they start the real hub on free ports, call it as each kind of client, crash a server to watch the supervisor bring it back, and try every way in that should be refused), and checks the sample settings files. The tests use the official MCP Python SDK and Node.js as extra clients when they are installed, and skip those two otherwise. A GitHub Actions job runs the same checks on Windows and Linux.

## What this is not

- **Not production security.** Tokens are signed with a shared key (HS256). A platform uses an identity provider with public-key signatures, and TLS everywhere. The checks are the same, and [security](docs/security.md) says what to change.
- **Not the real tools.** The servers read sample files. Each server's docstring says where you would call the real SAST, DAST or Nexus API instead; the tools, the gateway and the apps stay the same.
- **Not every MCP feature.** The servers answer with JSON and never stream, and they speak the `initialize` handshake (MCP revisions 2025-03-26 to 2025-11-25), which current clients, Claude Code included, use. Prompts, sampling and the newer stateless handshake are left out to keep the code short.
