# Deep dive: zero trust for agents

> Used in stages 3, 5 and 7. Zero trust means no request is trusted because of where it comes from. Every
> call proves who is making it, for whom, and is checked against policy, every time. Agents make this more
> important, not less: an agent is software that decides what to call next, and anything it reads can try
> to steer it.

## 1. The principles, applied to an agent

NIST SP 800-207 (Zero Trust Architecture, 2020) describes the ideas. For an agent they come down to six
rules:

| Principle | For a banking agent this means |
|---|---|
| Every call is authenticated | The agent, each sub-agent, each MCP tool server and the model server have their own workload identity |
| Every call is authorised, per request | The tool gateway decides each tool call from the user's identity, the tool's scope, the amount and the policy |
| Least privilege | A read tool's credentials can't write; the agent never holds the core-banking database password |
| Act on behalf of the user, visibly | Tool calls carry the customer's identity (delegated), not one all-powerful service account |
| Assume breach | Default-deny network policy; a hijacked agent can reach only its own tools and model |
| Inspect and log | Every gateway decision is logged with who, what, for whom, and why |

## 2. Identities in one turn

```mermaid
sequenceDiagram
    participant C as Customer app
    participant IdP as Identity provider
    participant A as Agent
    participant G as Tool gateway
    participant T as Transfer tool
    C->>IdP: sign in (MFA)
    IdP-->>C: user token (audience: bank-agent)
    C->>A: "Transfer 500 to Sam" + user token
    A->>IdP: exchange user token for a tool token (audience: bank-agent-tools, scope: transfer, 5 min)
    IdP-->>A: short-lived delegated token
    A->>G: transfer {amount: 500} + delegated token (mTLS)
    G->>G: check signature, audience, expiry, scope, limit, step-up age
    G-->>A: step_up required
    Note over C,G: Customer enters a one-time code, step-up time recorded
    A->>G: transfer {amount: 500} + delegated token
    G->>T: allow, with user id from the token
    T-->>G: done, audit record written
```

- **Token exchange** (OAuth 2.0 Token Exchange, RFC 8693) turns the customer's token into a short-lived token
  for one audience and narrow scopes. The agent never forwards the customer's sign-in token to tools.
- **Audience checks** stop a token meant for one service being replayed at another. Lab 5's `authorize()`
  rejects a token whose audience is not `bank-agent-tools`. The MCP authorization guidance makes the same
  point: a server should accept only tokens issued for it, and never pass a client's token through.
- **Step-up** is a fresh proof from the person (a one-time code) for risky actions; lab 5 accepts it for
  5 minutes.
- **Service-to-service** calls use mutual TLS or signed workload tokens (for example SPIFFE identities or
  a service mesh), so the gateway knows the call really came from the agent pod.

## 3. The tool gateway is the policy enforcement point

The model can propose anything. The gateway decides. Its checks, in order (lab 5 implements a teaching
version):

1. Is the token valid: signature, expiry, audience?
2. Is the tool on the allow list for this agent, and does the token have the tool's scope? (default deny)
3. Do the arguments pass validation: types, ranges, account ownership?
4. Is the action within the self-service limit? If not, send it to a person.
5. Does it need step-up, and is the step-up fresh?
6. Write the audit record, then call the tool with the user's identity from the token, never from the
   arguments.

Keep the policy as data (lab 5's `POLICY` table, or a policy engine such as Open Policy Agent) so security
can review and change it without reading agent code.

## 4. The network

The repo's [agent tier network policy](../../deploy/README.md) lets agent pods talk out only on port 443
and DNS. This module's [model tier policy](../deploy/k8s/networkpolicy.yaml) denies everything by default,
lets in only agent pods from the banking namespace and the monitoring namespace, and lets the model server
out only to DNS: a hijacked model server can't call home. Note the comment in that file: the two policies
must agree on the port (or you put TLS in front of the model server on 443).

## 5. Secrets

- Secrets live in a secrets manager or Kubernetes secrets with encryption at rest, never in images, prompts
  or the repository. The vLLM deployment reads its API key from a secret.
- Prefer short-lived credentials issued at run time (workload identity to the cloud provider) over
  long-lived API keys.
- The model never sees a secret. If a tool needs a key, the tool server holds it.

## 6. Mapping to the OWASP Agentic Top 10 (2026)

| Risk | Zero-trust control |
|---|---|
| ASI01 Agent Goal Hijack | A hijacked goal still meets the gateway's policy and step-up |
| ASI02 Tool Misuse and Exploitation | Default deny, scopes, argument validation, limits |
| ASI03 Identity and Privilege Abuse | Delegated short-lived tokens, audience checks, no shared super-user account |
| ASI07 Insecure Inter-Agent Communication | mTLS or signed tokens between agents; each sub-agent has its own identity and scopes |
| ASI08 Cascading Failures | Network isolation and per-agent limits contain one failure |
| ASI10 Rogue Agents | Audit log, anomaly alerts on gateway denials, kill switch per agent |

## Check yourself

1. Why must the gateway take the user ID from the token and not from the tool arguments?
2. What does an audience check stop?
3. The agent pod is compromised. List what it can still reach under this module's network policies.
