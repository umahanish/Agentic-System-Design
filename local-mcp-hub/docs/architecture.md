# Architecture: a shared MCP platform, shrunk to one laptop

## The pattern

A platform team publishes MCP servers once, and many consumers reuse them:

- **Ordinary applications** (a release pipeline, a dashboard, a chatbot backend) call tools such as "quality gate for project X" the same way they would call any internal API.
- **AI applications and assistants** (Claude Code, an in-house agent) get the same tools as their function list, so the model can decide which to call.

Nobody builds a SAST connector twice. Access, logging and upgrades are handled in one place.

## One request, end to end

```mermaid
sequenceDiagram
    autonumber
    participant App as release_gate.py
    participant GW as Gateway :8800
    participant N as nexus server :8813
    App->>GW: POST /oauth/token (client id + secret)
    GW-->>App: access token, 15 min, scopes sast:read dast:read nexus:read kb:read
    App->>GW: GET /registry (Bearer token)
    GW-->>App: servers, health, endpoints, tools I may call
    App->>GW: POST /mcp/nexus  tools/call check_policy (Bearer token)
    Note over GW: check token, rate limit, scope nexus:read<br/>write audit line, new request id
    GW->>N: same JSON-RPC message + X-Hub-Assertion (60 s, signed with a second key)
    Note over N: check assertion: signature, audience "mcp-server:nexus", expiry, scope
    N-->>GW: result
    GW-->>App: result (+ X-Request-Id)
```

## Design decisions

Each decision is written the way an architecture decision record is: what we chose, why, and what it costs.

**1. Remote MCP over Streamable HTTP, not stdio.**
Stdio servers run inside each client; every developer gets their own copy and their own credentials for the real tool. A shared platform needs one copy that many clients reach over the network. Streamable HTTP is the MCP transport for that. *Cost:* you must run, secure and monitor a service.

**2. Plain processes, not containers.**
Many company laptops cannot run Docker Desktop, and many company MCP servers are Windows services. Each server is `python hub.py serve <name>`, so the same command runs under the supervisor, Task Scheduler, WinSW or systemd. *Cost:* no image isolation; each server shares your Python and your user's rights. Containers remain the better choice where you can use them (see `../../deploy/`).

**3. A gateway in front, and servers that only trust the gateway.**
One place for sign-in, scopes, rate limits, audit and the registry, so each server stays small. Servers bind to 127.0.0.1 and accept only a short assertion signed by the gateway, so an app on the same machine cannot go around the gateway. The caller's own token never reaches a server: the MCP specification forbids that token passthrough, because a server could replay it elsewhere. *Cost:* one more hop (well under a millisecond locally) and one more process to keep up.

**4. Two kinds of credential.**
Apps are service accounts using OAuth 2.0 client credentials: a secret that never leaves the app, swapped for a 15-minute token. AI clients that can only send a fixed header (Claude Code, Claude Desktop) get a rotatable API key. Both carry scopes. *Cost:* API keys live longer than tokens, so they get a lower rate limit and are rotated with `hub.py rotate`.

**5. Scopes per tool, enforced twice.**
Each tool declares its scope (`kb:write` for `propose_article`). The gateway hides tools you cannot use from `tools/list` (the model never sees them) and refuses the call anyway if you try; the server checks again. *Cost:* a new tool needs a scope decision before it ships, which is the point.

**6. Per-server endpoints and one combined endpoint.**
`/mcp/<server>` keeps teams' tools apart and maps one-to-one to the company layout. `/mcp` merges every tool you may use (`sast__get_findings`), because many AI clients are easier to set up with one URL. The `__` separator keeps names inside the 64-character `[a-zA-Z0-9_-]` rule that Claude applies to tool names. *Cost:* very long tool names could pass 64 characters; keep server and tool names short.

**7. Stateless servers.**
No session id is needed, so any request can reach any copy of a server. On a real platform that allows several copies behind a load balancer and restarts without dropping users. *Cost:* no server-initiated messages (progress, sampling). None of these tools need them.

**8. Standard formats for the sample data.**
SARIF for SAST, ZAP JSON for DAST, the Nexus REST search shape for artifacts. Real scanner output works without code changes, and the step to the real APIs is one function per server.

## From laptop to platform

| Concern | Laptop (this folder) | Shared platform |
|---|---|---|
| Hosts | 127.0.0.1, one machine | Windows Server and Linux VMs, or Kubernetes |
| Process manager | supervisor, Task Scheduler, WinSW, systemd --user | Windows services, systemd units, Kubernetes deployments |
| Sign-in | HS256 tokens from `/oauth/token`, API keys | An identity provider (OAuth 2.1, RS256 or ES256, JWKS), managed identities |
| Transport security | Loopback; optional TLS on the gateway | TLS everywhere, mTLS between gateway and servers |
| Registry | `GET /registry` from `hub.toml` | Developer portal or API catalogue, owned per team |
| Logs | Files in `.hub\logs` | Central log platform, alerts on denied calls and error rates |
| Scale | One copy per server | Several copies behind a load balancer (servers are stateless) |
| Change | Edit `hub.toml`, restart | Pipeline, review, staged rollout |

The Linux column is close to what `linux/systemd/` already does: one unit per server, a gateway unit, and a target that starts them together. See [Linux](linux.md).

## Where the MCP specification fits

- Transport: Streamable HTTP. One endpoint; POST a JSON-RPC message; the reply is JSON (`application/json`), notifications get `202 Accepted`; GET returns 405 because these servers never push.
- Lifecycle: `initialize` negotiates a protocol revision (2025-03-26, 2025-06-18 or 2025-11-25); later requests may carry `MCP-Protocol-Version`, and an unknown one gets 400. `server/discover`, the probe of the newer stateless revision, answers "method not found", so newer clients fall back to `initialize`.
- Security: Origin checks against DNS rebinding, loopback binding, no token passthrough, least-privilege scopes.
- Tools carry `annotations` (`readOnlyHint` and others) and `_meta.localhub/requiredScope`, which the gateway reads.
