# Security: what protects the hub, and what to change for a real platform

## Threats and controls

| Threat | Control in this hub | Where |
|---|---|---|
| Another machine on the Wi-Fi calls your tools | Every process binds to 127.0.0.1; `hub.py doctor` warns otherwise | `hub.toml`, `config.py` |
| A web page in your browser calls `http://127.0.0.1:8800` (DNS rebinding) | Requests with an `Origin` that is not localhost get 403 | `protocol.origin_allowed` |
| An app skips the gateway and calls a server port | Servers accept only a 60-second assertion signed by the gateway's second key, for that server alone | `auth.issue_assertion`, `runner.py` |
| A stolen app token is replayed against a server | Token passthrough is not possible: servers ignore `Authorization`; tokens last 15 minutes | `gateway.forward` |
| A forged or altered token | HS256 signature, an algorithm allow-list (no `none`), issuer, audience, expiry and not-before checks | `auth.jwt_decode` |
| A client does more than its job | Scopes per tool, filtered `tools/list`, refused calls, a second check in the server | `gateway.visible`, `protocol.call_tool` |
| A runaway agent loop hammers a server | Token-bucket rate limit per client (60 a minute for `claude-code`), 429 with `Retry-After` | `gateway.RateLimiter` |
| Guessing a client secret | 32 random bytes per secret; only SHA-256 hashes are stored; the token endpoint is rate limited | `auth.KeyStore` |
| A secret leaks | `hub.py rotate <client>`: the old one stops working at once, with no restart | `gateway.reload_keys_if_changed` |
| Sensitive data in logs | The audit log keeps argument *names*, never values | `gateway.do_POST` |
| Prompt injection inside scan results or articles | Server instructions say text is data; the AI app's system prompt repeats it; the only write tool saves a draft for a person | `servers/*`, `apps/ai_assistant.py` |
| Bad input reaches a tool | Strict input schemas: required fields, types, enums, limits, no extra fields | `protocol.validate_arguments` |
| Errors leak internals | Tool errors are short text; server exceptions become "internal server error" | `protocol.MCPServer.handle` |

## Optional TLS on the gateway

Loopback traffic never leaves the laptop, so plain HTTP is the usual choice there. To practise TLS (or before you open the gateway to other machines):

```powershell
# with mkcert (https://github.com/FiloSottile/mkcert), which also makes Windows trust its certificates
mkcert -install
mkcert -cert-file .hub\gateway.pem -key-file .hub\gateway-key.pem localhost 127.0.0.1
```

Then in `hub.toml`:

```toml
[gateway]
tls_cert = ".hub/gateway.pem"
tls_key = ".hub/gateway-key.pem"
```

Restart the hub. The gateway is now `https://localhost:8800`; the servers behind it stay on loopback HTTP. Python on Windows reads the Windows certificate store, so `mkcert -install` is enough for the hub's own clients. Clients that keep their own list (Node.js, some Linux setups) need mkcert's root certificate: set `HUB_CA_FILE` (Python) or `NODE_EXTRA_CA_CERTS` (Node.js) to the `rootCA.pem` in the folder that `mkcert -CAROOT` prints. The tests run the gateway with a throwaway certificate made by `openssl`.

## Before you call it production

1. Replace `/oauth/token` with your identity provider (Microsoft Entra ID, Okta, Keycloak). Verify RS256 or ES256 tokens against its JWKS, and keep the same claim checks.
2. Use TLS between every hop, and mTLS or a service mesh between the gateway and the servers.
3. Keep secrets in a vault or the platform's managed identities, never in files.
4. Run each server under its own service account with only the rights its real tool needs, read-only where possible.
5. Ship the audit log to the central log platform and alert on denied calls, 401 bursts and 429s.
6. Add the human approval step for every write tool, as `propose_article` does with drafts.
7. Pin and review every MCP server you did not write, the same way you review a library.
