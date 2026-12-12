# 05. Production Readiness: From Prototype to a Real Deployment

The earlier chapters design the system. This one answers the questions you get the day you try to put it live:
how do people sign in, which tokens do we use, how fast may each user call us, how do the agents scale behind a
load balancer, where do the guardrails run, what can we host ourselves, how do we ship it to Kubernetes, and what
changes when traffic grows from 1 million to 2 or 5 million requests a day.

Everything here has working files you can run:

| Topic | Code or config in this repo |
|---|---|
| Token checks (JWT, JWKS, scopes) | [`implementations/agentcore/auth.py`](../implementations/agentcore/auth.py) |
| Rate limits, token budgets, in-flight cap | [`implementations/agentcore/ratelimit.py`](../implementations/agentcore/ratelimit.py) |
| Health checks, metrics, graceful shutdown | [`implementations/server.py`](../implementations/server.py) |
| Container image | [`implementations/Dockerfile`](../implementations/Dockerfile) (shared) and `implementations/domains/<domain>/Dockerfile` (one per domain) |
| Load balancer on one machine | [`deploy/compose/`](../deploy/compose/) |
| Kubernetes, autoscaling, per-domain sizes | [`deploy/k8s/`](../deploy/k8s/) |
| Gateway sign-in check and shared rate limits | [`deploy/k8s/gateway/`](../deploy/k8s/gateway/) |
| 1M, 2M and 5M sizing | `python3 tools/capacity_calculator.py --growth` |
| Step-by-step commands | [`deploy/README.md`](../deploy/README.md) |

Each domain has its own page with its sign-in choices, limits, guardrails and sizes:
[healthcare](../01-healthcare/production-readiness.md) · [banking](../02-banking/production-readiness.md) ·
[airline](../03-airline/production-readiness.md) · [e-commerce](../04-ecommerce/production-readiness.md) ·
[insurance](../05-insurance/production-readiness.md)

```mermaid
flowchart LR
    subgraph Client
      A[Web / mobile app]
    end
    subgraph Identity
      IDP[(Identity provider<br/>SSO, MFA)]
    end
    subgraph Edge
      W[CDN + WAF<br/>per-IP limits, bots]
      G[API gateway<br/>JWT check, per-user limits]
    end
    subgraph Cluster["Kubernetes cluster (per domain namespace)"]
      S[Service] --> P[Agent pods<br/>auth, limits, guardrails, agent loop]
      P --> GR[Guardrail models<br/>optional, self-hosted]
      HPA[Autoscaler] -.-> P
    end
    subgraph Data
      R[(Redis<br/>sessions, counters, cache)]
      DB[(Systems of record<br/>via tool APIs)]
    end
    LLM[(Claude<br/>API, Bedrock, Vertex AI, Foundry)]
    A -->|1 sign in| IDP
    A -->|2 HTTPS + access token| W --> G --> S
    IDP -. public keys .-> G
    P --> R
    P -->|token exchange| DB
    P --> LLM
```

---

## 1. Sign-in: OAuth 2.0, OIDC and SSO

![Sign-in and tokens, animated](../assets/auth-flow.svg)

### 1.1 "OAuth or Auth2?" The words, untangled

| Name | What it is | What it gives you | Use it for |
|---|---|---|---|
| **OAuth 2.0** | A standard for **authorization**: letting an app call an API on a user's behalf without seeing their password | An **access token** (and often a refresh token) | Every API call to the agent and from the agent to tools |
| "Auth2", "OAuth2" | Not a separate standard. People mean OAuth 2.0 | | |
| **OAuth 2.1** | A cleanup of OAuth 2.0 that keeps only the safe parts: PKCE required, no implicit flow, no password grant | Same tokens | Follow it as your rule book even if your provider still says "2.0" |
| **OpenID Connect (OIDC)** | A thin layer on top of OAuth 2.0 for **authentication**: who the user is | An **ID token** (a signed JWT about the user) | Single sign-on into your app |
| **SAML 2.0** | An older XML-based SSO standard, common in enterprises | A signed assertion | Only when a customer's identity provider cannot do OIDC |
| **JWT** | A token format (signed JSON), not a protocol | | ID tokens and most access tokens |

The short rule: **OIDC to sign people in, OAuth 2.0 access tokens to call APIs.** They are the same login flow; OIDC
just adds the ID token.

### 1.2 Which single sign-on to use

Pick by **who** signs in, not by brand. Most companies end up with two: one for staff, one for customers.

| Who signs in | What to use | Common products | Why |
|---|---|---|---|
| Employees, contractors, call-centre staff, adjusters, clinicians | **Workforce SSO** with OIDC (SAML only for old apps), MFA, conditional access, SCIM for joiners and leavers | Microsoft Entra ID, Okta Workforce, Google Workspace, Ping | They already have one company account; you get MFA, device checks and instant offboarding for free |
| Customers, patients, travellers, policyholders | **Customer identity (CIAM)** with OIDC, social login if you want it, passkeys, account recovery | Auth0, Okta Customer Identity, Amazon Cognito, Microsoft Entra External ID, Keycloak (self-hosted), Ory | Built for millions of users, self sign-up, branding, consent screens |
| Business partners (brokers, travel agents, merchants) | **Federation**: their own identity provider connects to yours with OIDC or SAML | Your workforce or CIAM product, B2B features | They manage their own staff; you never hold their passwords |
| Other services and jobs (no human) | **Client credentials** or **workload identity**, never a person's account | Kubernetes service account tokens, AWS IRSA, GCP and Azure workload identity, SPIFFE | Short-lived credentials with no secret to leak |

Regulated extras, covered on each domain page:

- **Banking:** FAPI 2.0 security profile (PAR, PKCE, sender-constrained tokens with DPoP or mTLS) and strong customer authentication (SCA) for payments.
- **Healthcare:** SMART on FHIR scopes such as `patient/Appointment.read` when the agent reads an EHR.
- **Everyone with staff access to personal data:** phishing-resistant MFA (passkeys or FIDO2 keys) for staff.

### 1.3 Which OAuth flow for which caller

| Caller | Flow | Notes |
|---|---|---|
| Web app, single-page app, mobile app | **Authorization code + PKCE** | Never the implicit flow, never the password grant. Keep tokens out of `localStorage` when you can: a small backend-for-frontend (BFF) that holds tokens in an HTTP-only cookie is safest for browsers |
| Kiosk, TV, airport self-service screen | **Device authorization grant** | The user finishes sign-in on their phone |
| Backend job or another service | **Client credentials**, or better, workload identity | One client per service, smallest scopes |
| The agent calling a tool **for the user** | **Token exchange (RFC 8693)** | Swap the user's token for a new one with one audience (that tool API), fewer scopes and a few minutes of life. The tool then enforces the user's own rights |
| High-risk APIs (payments, records) | Add **sender-constrained tokens**: DPoP or mutual TLS | A stolen token is useless without the private key |

### 1.4 Token types and how long they live

| Token | Format | Who reads it | Typical life | Rules |
|---|---|---|---|---|
| ID token | JWT | Only the client app | 5 to 60 min | Never send it to an API. It proves who signed in, not what they may do |
| Access token | JWT (or opaque + introspection) | Your gateway and API | **5 to 15 min** | Check signature, issuer, audience, expiry, scope on every request |
| Refresh token | Opaque | Only the identity provider | Hours to days, sliding | **Rotate** on every use and detect reuse. Store server-side for browsers |
| Downscoped tool token | JWT from token exchange | One tool API | **2 to 5 min** | Audience = that tool only. Contains `act` (the agent) and `sub` (the user) |
| Model API key | Opaque secret | Model provider | Rotate every 90 days or less | Server-side only, in a secret manager. Better: workload identity to Bedrock, Vertex AI or Foundry so there is no key |
| Dev token (this repo) | HS256 JWT | The starter server | 15 min | `AUTH_MODE=hs256` is for laptops and classrooms only |

### 1.5 What the API must check on every request

This is exactly what [`TokenVerifier`](../implementations/agentcore/auth.py) does, and what the gateway's
[`SecurityPolicy`](../deploy/k8s/gateway/security-policy.yaml) does in front of it:

| Check | Fails with | Why |
|---|---|---|
| A `Bearer` token is present | 401 | No anonymous calls to the agent |
| Algorithm is on an allow-list (`RS256`, or `HS256` in dev). Never `none` | 401 | Stops algorithm-confusion attacks |
| Signature matches a key from the provider's **JWKS** (fetched and cached, refreshed when a new `kid` appears) | 401 | Keys rotate without a deploy |
| `iss` equals your provider | 401 | Tokens from other tenants or providers are refused |
| `aud` contains `agent-api` | 401 | A token minted for another API cannot be replayed here |
| `exp`, `nbf`, `iat` with 30 s leeway, and the token is not older than 1 hour | 401 | Stolen tokens die quickly |
| Required scope (`agent:chat`) present | **403** | Signed in, but not allowed to use the agent |
| `sub` becomes the user id; sessions are keyed by user + session id | | One user can never read another user's conversation |

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant App as App (BFF)
    participant IdP as Identity provider
    participant GW as Gateway
    participant Pod as Agent pod
    participant STS as Token exchange
    participant Tool as Tool API
    U->>App: open app
    App->>IdP: /authorize (code + PKCE challenge)
    U->>IdP: sign in with SSO + MFA
    IdP-->>App: one-time code
    App->>IdP: /token (code + PKCE verifier)
    IdP-->>App: ID token, access token (10 min), refresh token
    App->>GW: POST /chat, Authorization: Bearer <access token>
    GW->>GW: check JWT with cached JWKS, copy sub to x-user-id
    GW->>Pod: forward request
    Pod->>Pod: check JWT again, rate limits, guardrails
    Pod->>STS: exchange user token for tool token (aud=orders-api, 5 min)
    STS-->>Pod: downscoped token
    Pod->>Tool: call with downscoped token
    Tool-->>Pod: only this user's data
    Pod-->>App: answer
```

### 1.6 How to configure it

**In the identity provider** (names differ a little between products):

1. Create an **API** (resource server) with identifier `agent-api` and a scope `agent:chat`. Add finer scopes per domain if you need them (for example `payments:initiate`).
2. Create an **application** for each client: a web or mobile app with authorization code + PKCE, allowed redirect URLs, access token life 10 minutes, refresh token rotation on.
3. Add a custom claim `tenant` if one deployment serves several business units or customers.
4. Turn on MFA (passkeys where possible) and, for staff, conditional access and SCIM provisioning.
5. Write down the **issuer** URL and the **JWKS** URL (usually `<issuer>/.well-known/openid-configuration` lists both).

**In the agent** ([`deploy/k8s/base/kustomization.yaml`](../deploy/k8s/base/kustomization.yaml)):

```bash
AUTH_MODE=jwks
AUTH_ISSUER=https://login.example.com/
AUTH_JWKS_URL=https://login.example.com/.well-known/jwks.json
AUTH_AUDIENCE=agent-api
AUTH_REQUIRED_SCOPE=agent:chat
AUTH_LEEWAY_SECONDS=30
AUTH_MAX_TOKEN_AGE_SECONDS=3600
```

**At the gateway** ([`deploy/k8s/gateway/security-policy.yaml`](../deploy/k8s/gateway/security-policy.yaml)), trimmed:

```yaml
jwt:
  providers:
    - name: company-idp
      issuer: https://login.example.com/
      audiences: ["agent-api"]
      remoteJWKS: { uri: https://login.example.com/.well-known/jwks.json }
      claimToHeaders:
        - { header: x-user-id, claim: sub }
```

Check the token **in both places**. The gateway stops junk early and cheaply; the pod check means a request that
reaches the pod some other way (a misconfigured route, a port-forward) is still refused.

**Try it locally:**

```bash
cd implementations
export AUTH_MODE=hs256 AUTH_HS256_SECRET="$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')"
python server.py --domain banking --mock &
curl -s -o /dev/null -w '%{http_code}\n' -X POST localhost:8080/chat -d '{"session_id":"s1","message":"hi"}'   # 401
TOKEN=$(python -m agentcore.auth student1)
curl -s -X POST localhost:8080/chat -H "authorization: Bearer $TOKEN" -d '{"session_id":"s1","message":"What is my balance?"}'
```

### 1.7 The agent's own identity

- The agent acts **on behalf of** the user. It never holds a standing super-user credential for systems of record.
- Every tool call carries the user's identity (via token exchange) so the tool's own access rules still apply.
- The agent has its own workload identity too, so logs show both: `sub=user-123, act=agent-banking`.
- High-risk steps (payments, coverage decisions) need a **fresh** user approval such as a passkey prompt, not just a valid session. See the [human-in-the-loop levels](03-security-and-guardrails.md#6-human-in-the-loop-policy-matrix).

---

## 2. API rate limits and token budgets

![Rate limits and token budgets, animated](../assets/rate-limit-layers.svg)

"Tokens" means two different things here, and you need limits on both:

- **Requests** per user, per tenant, per IP: protects your service.
- **Model tokens** (the units the LLM reads and writes): protects your budget and the provider quota.

### 2.1 The layers

| Layer | Where | Limit by | Example setting | Response when exceeded |
|---|---|---|---|---|
| 1. Edge / WAF | CDN, cloud WAF | IP, country, bot score | 20 req/s per IP, burst 40 ([nginx](../deploy/compose/nginx.conf)) | 429 or a challenge |
| 2. Per user | API gateway, counters in **Redis** so all gateway replicas agree | `sub` claim | 10 to 30 requests a minute ([traffic-policy](../deploy/k8s/gateway/traffic-policy.yaml)) | 429 + `Retry-After` |
| 3. Per domain or tenant | API gateway | route, `tenant` claim | ~3x planned peak | 429 |
| 4. Token bucket | Each pod ([`ratelimit.py`](../implementations/agentcore/ratelimit.py)) | user id | `RATE_LIMIT_PER_MINUTE=20`, `RATE_LIMIT_BURST=10` | 429 + `Retry-After` |
| 5. Daily model-token budget | Each pod (Redis in production) | user id | `DAILY_TOKEN_BUDGET=200000` | 429 until midnight UTC |
| 6. In-flight cap | Each pod | whole pod | `MAX_INFLIGHT=50` | 503, the gateway retries on another pod |
| 7. Per-request caps | Agent loop | each chat | `AGENT_MAX_STEPS=8`, `AGENT_MAX_TOKENS=4096`, `AGENT_MAX_INPUT_CHARS=4000` | The loop stops and says so |
| 8. Provider quota | Model provider | your organisation | Requests per minute, input and output tokens per minute | Provider 429: retry with backoff, route to the cheaper tier or a second platform |

### 2.2 How a token bucket works

Each user has a bucket that holds up to `burst` tokens and refills at `per_minute / 60` tokens a second. A request
takes one token. An empty bucket means 429, and the server tells the client exactly how long to wait:

```http
HTTP/1.1 429 Too Many Requests
Retry-After: 3
RateLimit-Policy: 20;w=60;burst=10
X-Request-ID: 6f1c...
```

In the starter code the bucket lives in memory, which is correct for **one pod**. With many pods the same user
lands on different pods, so the shared limit must live in **Redis** (the gateway's rate-limit service does this for
you). Keep the in-pod bucket anyway as a second line of defence.

### 2.3 Plans and tiers

Make limits a **property of the user's plan**, read from a token claim or a lookup, not a constant:

| Plan | Requests a minute | Model tokens a day | Model tier |
|---|---|---|---|
| Guest / anonymous | 5 | 20,000 | Small tier only |
| Signed-in customer | 20 | 200,000 | Router decides |
| Staff | 60 | 1,000,000 | Router decides |
| Internal batch jobs | Use the Batches API instead of the chat path | separate budget | |

### 2.4 Living inside the provider quota

At 1M requests a day the domains need roughly 100 to 570 million model tokens a minute at peak
(`tools/capacity_calculator.py --growth`). Plan for it:

1. Ask the provider for the quota **before** launch, with your peak numbers.
2. Cut tokens: prompt caching for the long system prompt and tool list, the semantic cache for FAQs, the router sending simple turns to the small tier, `effort` set per route. See [cost levers](04-scaling-to-1m-requests.md#6-cost-levers-in-order).
3. Retry provider 429s and 529s with exponential backoff and jitter, honouring `retry-after`. The SDK does a few retries by default.
4. Keep a second platform ready (for example the Claude API plus Amazon Bedrock or Google Vertex AI) for failover at large scale.

---

## 3. Load balancing and scaling the agents

### 3.1 Why agents are different from web requests

A chat turn lasts **seconds to tens of seconds** because the pod waits on the model and the tools. The pod is
mostly idle while it waits, so:

- **CPU is a poor scaling signal.** A pod can be full (50 open chats) at 20% CPU.
- **Concurrency is the right signal.** Little's law: `concurrent chats = requests per second x seconds per chat`.
- **Round robin is a poor load-balancing rule.** One pod can collect several slow chats. Use **least request** (Envoy) or **least connections** (nginx `least_conn`), as the files in this repo do.
- **Pods must be stateless.** Conversation state lives in Redis (the starter's in-memory `SessionStore` shows the shape), so any pod can serve the next message and you never need sticky sessions.
- **Streaming** (server-sent events) keeps connections open: set gateway timeouts above your longest turn (90 s here) and idle timeouts on the load balancer to match.

### 3.2 The scaling loop

```mermaid
flowchart LR
    P[Agent pods<br/>/metrics: agent_inflight_requests] --> PR[Prometheus]
    PR --> AD[prometheus-adapter<br/>or KEDA]
    AD --> HPA["HPA: target 33 chats per pod<br/>(MAX_INFLIGHT 50, about 1.5x headroom)"]
    HPA -->|add or remove pods| D[Deployment]
    D --> P
    HPA -. pods pending .-> CA[Cluster autoscaler or Karpenter<br/>adds nodes]
```

| Setting | Value in this repo | Why |
|---|---|---|
| Scale metric | `agent_inflight_requests`, average 33 per pod, plus CPU 70% as a safety net | Scales on real load |
| Scale up | Can double every 30 s, no waiting window | Spikes arrive fast |
| Scale down | 5 min window, at most 20% a minute | Avoid cutting pods that still have chats |
| `minReplicas` | Average-load pods, at least 3 (one per zone) | Survive a zone loss without a cold start |
| `maxReplicas` | Peak pods from the calculator | Also a cost ceiling |
| Readiness | `/readyz` returns 503 while draining | The load balancer stops sending new chats first |
| Shutdown | `preStop` 5 s, then SIGTERM, then up to 20 s to finish open chats, `terminationGracePeriodSeconds: 35` | Zero dropped chats during deploys and scale-down |
| Disruption budget | At most 25% unavailable | Node upgrades cannot take the service down |
| Spread | Across zones and nodes | One failure never takes many pods |

### 3.3 Sizing one pod

The starter pod requests `250m` CPU and `256Mi` memory and serves up to 50 chats. Measure your own: run a load
test against one pod with the **mock model plus an artificial delay** that matches your p95 model latency, raise
`MAX_INFLIGHT` until p95 latency or memory starts to climb, then set the HPA target to about two thirds of that.

---

## 4. Guardrails in production

The starter's guardrails ([`guardrails.py`](../implementations/agentcore/guardrails.py)) are fast rules: PII
tokenizing, injection patterns, topic blocks, red flags. In production you keep those **and** add model-based
checks, and you run them as a measured, versioned service.

```mermaid
flowchart LR
    IN[User message] --> R1[Rules, under 5 ms<br/>size, PII regex, injection patterns, red flags]
    R1 --> C1[Classifier, 20 to 80 ms<br/>injection and harm model]
    C1 --> PII[PII detector<br/>Presidio or cloud DLP]
    PII --> AG[Agent loop<br/>tool policy and approvals]
    AG --> O1[Output checks<br/>PII leak, grounded in sources, schema, tone]
    O1 --> OUT[Answer]
    C1 -. verdicts .-> LOG[(Audit + metrics)]
    O1 -. verdicts .-> LOG
```

### 4.1 What to run

| Check | Input or output | Options | Self-hostable |
|---|---|---|---|
| Size, rate, encoding | Input | Starter code, gateway | Yes |
| PII detection and masking | Both | Microsoft Presidio, cloud DLP (AWS Comprehend, Google DLP, Azure AI Language) | Presidio yes |
| Prompt injection and jailbreak | Input, and every tool result | Rules in the starter, a fine-tuned classifier (for example Llama Prompt Guard), or a small Claude model as a classifier | Open-weight classifiers yes, on vLLM or TGI |
| Harmful content | Both | Llama Guard, cloud content-safety APIs, a small Claude model as a classifier | Llama Guard yes |
| Conversation rails (topics, flows) | Both | NVIDIA NeMo Guardrails, Guardrails AI | Yes |
| Tool and action policy | Tool calls | Starter `policy.py`, Open Policy Agent (OPA) or Cedar | Yes |
| Grounding and citations | Output | Check that claims match retrieved sources; a small model as judge | Yes |
| Structured output | Output | JSON schema validation, Claude structured outputs | Yes |

Claude itself also declines unsafe requests. On models that support it, the starter turns on the API's
**server-side refusal fallback** (`AGENT_USE_FALLBACKS=true`) so a refused request is retried on a fallback model
instead of failing the user.

### 4.2 How to run them

- **Latency budget.** Give guardrails a fixed budget (for example 150 ms total) and measure it in `/metrics`.
- **Run in parallel.** Start the input classifier and the first model call together; throw the model result away if the classifier blocks.
- **Fail closed or open, on purpose.** If the classifier service is down: high-risk domains (payments, clinical, claims decisions) **fail closed** (refuse politely). Low-risk FAQ traffic may **fail open** with the rules layer still on and an alert raised.
- **Shadow first.** A new guardrail runs in log-only mode for a week, you check false positives, then you enforce it.
- **Version and test them.** Guardrail prompts, thresholds and patterns are code: in Git, reviewed, and covered by the domain eval cases (`python run.py --domain <name> --mock --evals`).
- **Treat tool output as untrusted.** Retrieved documents, emails, product reviews and web pages can contain instructions. The starter wraps them with `wrap_untrusted`; keep that in production.
- **Where they run.** Rules stay in the agent pod. Model-based checks run as a separate Deployment (GPU node pool for open-weight models) behind a Service, scaled on its own.

---

## 5. Self-hosted options

You can run almost every layer yourself. The exception is Claude's model weights, which are not available for
self-hosting; you reach Claude through the Claude API or a cloud platform, and you can keep the traffic on private
networking.

| Layer | Managed | Self-hosted (open source) | Notes |
|---|---|---|---|
| Agent runtime | Claude Managed Agents, cloud agent services | **This starter**, the Claude Agent SDK, LangGraph, your own loop on Kubernetes | Self-hosting gives full control of tools, data and network |
| API gateway | Cloud API gateways, Apigee | **Envoy Gateway** (used here), Kong, NGINX, Apache APISIX | JWT checks, rate limits, routing |
| LLM gateway | | LiteLLM proxy, Envoy AI Gateway, Portkey (self-hosted edition) | One place for model keys, budgets, logging, failover between platforms |
| Claude models | Claude API, Amazon Bedrock, Google Vertex AI, Microsoft Foundry | Not available | Use PrivateLink, Private Service Connect or private endpoints to keep traffic off the internet |
| Open-weight models for guardrails, embeddings, or air-gapped cases | Cloud model hosting | **vLLM**, Hugging Face TGI, Ollama (dev only), on GPU nodes | Llama Guard, Prompt Guard, embedding models |
| Identity | Entra ID, Okta, Auth0, Cognito | **Keycloak**, Ory, Authentik | Keycloak is the common self-hosted OIDC choice |
| Sessions, counters, cache | ElastiCache, Memorystore, Azure Cache | **Redis** or Valkey | |
| Vector store | Managed vector databases | **pgvector**, Qdrant, Weaviate, Milvus | |
| Observability | Datadog, cloud monitoring | **OpenTelemetry**, Prometheus, Grafana, Loki, Tempo, **Langfuse** (LLM traces) | |
| Secrets | Cloud secret managers | HashiCorp Vault, plus External Secrets Operator | |
| Policy | | Open Policy Agent, Kyverno (cluster policy) | |

When to self-host the model layer with open weights: strict data-residency or air-gapped sites, very high volume
of small classification calls, or guardrail models you want to tune. When not to: your main reasoning agent, where
a frontier model's quality, safety training and the provider's operations are worth more than the savings.

---

## 6. Docker and Kubernetes

![From pull request to production, animated](../assets/deploy-pipeline.svg)

### 6.1 The image

[`implementations/Dockerfile`](../implementations/Dockerfile): `python:3.12-slim`, dependencies first for layer
caching, only the code it needs, a non-root user (uid 10001), audit log to stdout, a health check, and it runs with
a **read-only root filesystem**. Build once, promote the same image through test, staging and production; only
configuration changes between environments.

Each domain also has **its own Dockerfile** (for example
[`implementations/domains/banking/Dockerfile`](../implementations/domains/banking/Dockerfile)). It copies only the
shared core and that one domain, and fixes `AGENT_DOMAIN` and the domain's default limits inside the image. The
domain overlays in Kubernetes use these images (`ghcr.io/your-org/agent-<domain>`), so each domain is released,
scanned and audited on its own, and an image cannot be started as the wrong domain. The shared image stays for
classroom demos. [`deploy/README.md`](../deploy/README.md#step-2b-all-five-domains-each-from-its-own-dockerfile)
compares the two and runs all five together with Docker Compose.

### 6.2 The cluster layout

| Object | File | What it does |
|---|---|---|
| Namespace per domain, `restricted` pod security | `overlays/<domain>/namespace.yaml` | Each domain is isolated; pods cannot run as root |
| Deployment | `base/deployment.yaml` | Probes, drain, resources, zone spread, read-only filesystem, no service-account token |
| Service | `base/service.yaml` | Stable address for the gateway |
| HPA | `base/hpa.yaml` + overlay patch | Scales on chats in flight, sized per domain |
| PodDisruptionBudget | `base/pdb.yaml` | Safe node upgrades |
| NetworkPolicy | `base/networkpolicy.yaml` | Only the gateway and monitoring may call the pods; pods may only reach DNS and HTTPS |
| ConfigMap | generated from `kustomization.yaml` | All settings, per domain |
| Secret | `addons/external-secret.yaml` | Model API key from a secret manager |
| Gateway, routes, policies | `gateway/` | HTTPS, sign-in check, shared rate limits, timeouts, retries |

```bash
python3 tools/check_deploy.py                    # offline check of every file
kubectl apply -k deploy/k8s/overlays/demo-mock   # classroom cluster, no API key (see deploy/README.md)
kubectl apply -k deploy/k8s/overlays/banking     # a real domain
```

### 6.3 Releasing safely

- **GitOps:** Argo CD or Flux applies what is in Git; a release is a commit that changes the image tag.
- **Canary:** Argo Rollouts or Flagger sends 5% of traffic to the new version and watches error rate, latency and guardrail hit rate before going further.
- **Prompts and models are releases too.** A new system prompt, tool description or model id goes through the same evals and canary as code.
- **Rollback** is reverting one commit.

---

## 7. Operating it

| Signal | Where | Alert when |
|---|---|---|
| Error rate (5xx) | `agent_requests_total` | Over 2% for 10 min ([alerts](../deploy/k8s/addons/alerts.yaml)) |
| p95 answer time | `agent_request_seconds` | Over your SLO (for example 20 s) |
| Pods at max | HPA status | At `maxReplicas` for 15 min |
| Limited users | 429 share | Over 5%: limits too tight, or abuse |
| Model tokens | `agent_llm_tokens_total` | Daily spend above forecast |
| Guardrail blocks | audit log | Sudden jump: attack or a broken guardrail |
| Drain | `agent_draining` | Pods stuck draining |

Keep the **audit log** (stdout, JSON, one line per event) in a write-once store for the period your regulator
requires. Write runbooks for: provider outage, provider 429 storm, identity provider outage, a guardrail that blocks
everyone, and a cost spike.

---

## 8. What 1M, 2M and 5M requests a day need

![Growing from 1M to 5M requests a day, animated](../assets/scale-growth.svg)

From `python3 tools/capacity_calculator.py --growth` (same assumptions as [chapter 04](04-scaling-to-1m-requests.md):
routing and caching on, p95 latency per domain, 50 chats per pod, 1.5x headroom):

| Domain | Volume | Peak req/s | Chats at once | Pods at peak | HPA min | Model tokens/min at peak | LLM cost/day |
|---|---|---|---|---|---|---|---|
| Healthcare | 1M | 46 | 694 | 21 | 6 | 143 M | $46,438 |
| | 2M | 93 | 1,389 | 42 | 11 | 285 M | $92,876 |
| | 5M | 231 | 3,472 | 105 | 27 | 713 M | $232,190 |
| Banking | 1M | 69 | 556 | 17 | 3 | 99 M | $22,160 |
| | 2M | 139 | 1,111 | 34 | 6 | 198 M | $44,320 |
| | 5M | 347 | 2,778 | 84 | 14 | 495 M | $110,800 |
| Airline | 1M | 231 | 2,315 | 70 | 4 | 450 M | $25,951 |
| | 2M | 463 | 4,630 | 139 | 7 | 900 M | $51,902 |
| | 5M | 1,157 | 11,574 | 348 | 18 | 2,250 M | $129,755 |
| E-commerce | 1M | 289 | 1,736 | 53 | 3 | 389 M | $13,504 |
| | 2M | 579 | 3,472 | 105 | 5 | 778 M | $27,008 |
| | 5M | 1,447 | 8,681 | 261 | 11 | 1,945 M | $67,520 |
| Insurance | 1M | 174 | 3,472 | 105 | 7 | 566 M | $64,676 |
| | 2M | 347 | 6,944 | 209 | 14 | 1,133 M | $129,352 |
| | 5M | 868 | 17,361 | 521 | 35 | 2,832 M | $323,380 |

These are teaching numbers from the calculator's assumptions; replace them with your own measurements.

## 9. Growing from 1M to 2M and 5M requests a day

Pods scale in a straight line, and Kubernetes makes that the easy part. What breaks first is everything that does
**not** scale by adding pods.

```mermaid
flowchart LR
    A["1M a day<br/>one region, 3 zones<br/>HPA + one Redis<br/>provider quota for 1x"] --> B["2M a day<br/>same region<br/>Redis cluster, gateway x2<br/>quota x2, cut tokens 30%+"]
    B --> C["5M a day<br/>2+ regions active-active<br/>cells per tenant group<br/>second model platform"]
```

| Area | 1M a day | Going to 2M | Going to 5M |
|---|---|---|---|
| Agent pods | HPA min/max from the overlay | Double `maxReplicas` (numbers in each overlay's header) | 5x, and split into **cells** (several independent copies of the stack, each serving a slice of users) so one bad deploy or hot tenant hurts only one cell |
| Nodes | Cluster autoscaler | Karpenter or a warm buffer of spare nodes so new pods start in seconds | Separate node pools for agents, guardrail models (GPU) and data |
| Model quota | Agreed for 1x peak | Ask for 2x **weeks before**; add prompt caching and route more turns to the small tier | Spread across two platforms (for example the Claude API and Bedrock or Vertex AI) with failover in the LLM gateway |
| Cost | Tracked daily | Cost per conversation becomes a KPI; batch anything not real-time | Committed-use pricing; per-tenant budgets enforced in the gateway |
| Rate limits | Gateway + Redis | Redis cluster for counters; review plan limits | Limits per cell and per region |
| Sessions and cache | One Redis with replica | Redis cluster, sharded | Per region, with users pinned to a home region |
| Tool backends | Called directly | Add caching, connection pools and circuit breakers; agree rate limits with each system owner | Queue writes (claims, orders) and process them asynchronously; read replicas |
| Gateway | 2 replicas | Autoscaled, 3+ | Global load balancer or GeoDNS in front of regional gateways |
| Regions | One | One, with a tested restore plan | Two or more active-active, or active-passive with regular failover drills |
| Testing | Load test at 2x peak | Load test at 2x the new peak with real traffic shape | Game days: kill a zone, a region, the model provider |
| People | On-call rota | Runbooks for each alert | A capacity review every month |

The order that saves the most money as you grow: **cache → route to cheaper models → trim prompts → batch → then
add capacity.** Every 10% of tokens you remove at 5M a day is worth more than any pod tuning.

---

## 10. Go-live checklist

- [ ] Users sign in with SSO (OIDC); staff use phishing-resistant MFA
- [ ] Access tokens last 10 to 15 minutes; refresh tokens rotate
- [ ] The gateway **and** the pod check signature, issuer, audience, expiry and scope
- [ ] Tools are called with downscoped, short-lived tokens for the user, never a super-user key
- [ ] The model API key is in a secret manager (or replaced by workload identity) and rotates
- [ ] Rate limits per IP, per user and per tenant; daily token budgets; in-flight cap; per-request step and token caps
- [ ] Provider quota agreed for 2x the planned peak
- [ ] Guardrails measured for latency and false positives; fail-closed rules for high-risk actions
- [ ] Human approval for every irreversible or regulated action
- [ ] Image is non-root, read-only, scanned and signed
- [ ] Probes, graceful drain, disruption budget and zone spread in place
- [ ] HPA scales on chats in flight; cluster can hold `maxReplicas`
- [ ] Network policies, namespace isolation, TLS everywhere
- [ ] Metrics, traces, audit log, alerts and runbooks
- [ ] Evals run in CI; canary releases; one-commit rollback
- [ ] Load test at 2x peak and a failover drill passed
- [ ] Compliance sign-off for the domain (see each domain's page)
