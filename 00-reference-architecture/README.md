# 00. Reference Architecture for Production Agentic Systems

This is the shared blueprint. Every domain scenario in this repository starts from it and then changes the tools, data, guardrails and scale profile for its industry.

- Next: [Prototype to production](01-prototype-to-production.md)
- Deep dive: [Component LLD](02-component-lld.md) · [Security and guardrails](03-security-and-guardrails.md) · [Scaling to 1M requests](04-scaling-to-1m-requests.md) · [Production readiness](05-production-readiness.md): sign-in, rate limits, Kubernetes, 1M to 5M
- Pictures: [Visual guide](visual-guide.md), with an animated diagram for every component
- Code: [Starter code](../implementations/README.md) that implements this blueprint, runnable with no API key

![One request through the reference architecture, animated](../assets/request-lifecycle.svg)

## 1. What is an agentic system?

| Pattern | Who decides the next step? | Example | Use it when |
|---|---|---|---|
| Single LLM call | Nobody, one shot | Summarize a document | The task is one transformation |
| Workflow (chain) | Your code | Extract, then validate, then file | Steps are known in advance |
| Agent | The model, inside guardrails | "Rebook me on the next flight that gets me home tonight" | Steps depend on what the agent discovers |
| Multi-agent | A lead agent delegates to specialists | Prior authorization: clinical, payer-rules and document agents | Sub-tasks need different tools, context or permissions |

An **agent** is a loop: the model reads the goal and context, chooses a tool, your code runs the tool, the result goes back to the model, and the loop repeats until the goal is met or a limit is reached. Production engineering is mostly about everything **around** that loop.

```mermaid
flowchart LR
    G["Goal and context"] --> M["Model reasons<br/>and picks an action"]
    M -- "tool call" --> P{"Policy check<br/>allowed?"}
    P -- "yes" --> T["Tool runs<br/>with user's scoped identity"]
    P -- "needs approval" --> H["Human approves<br/>or rejects"]
    H --> T
    P -- "no" --> M
    T -- "observation" --> M
    M -- "final answer" --> O["Output guardrails"] --> R["Response"]
    M -. "step or budget limit" .-> E["Escalate to human"]
```

## 2. The layered architecture

The diagram below is the full production blueprint. Read it top to bottom: a request enters at the edge, passes the safety and efficiency layers, reaches the agent core, and every component reports to the platform layer at the bottom.

```mermaid
flowchart TB
    subgraph CH["1. Channels"]
        WEB["Web chat"]
        MOB["Mobile app"]
        VOICE["Voice / IVR<br/>speech to text"]
        API["Partner API"]
        STAFF["Staff console<br/>agents, clinicians, adjusters"]
    end

    subgraph EDGE["2. Edge and access"]
        CDN["CDN and WAF<br/>bot and DDoS protection"]
        GW["API gateway<br/>OIDC / OAuth2, mTLS,<br/>rate limits, quotas, request IDs"]
        SESS["Session service<br/>SSE / WebSocket streaming"]
    end

    subgraph SAFE["3. Safety and efficiency"]
        IG["Input guardrails<br/>PII detection, prompt-injection<br/>classifier, topic and policy filter"]
        SCACHE["Semantic cache<br/>embedding similarity + TTL"]
        ROUTER["Model router<br/>intent, complexity, risk tier"]
    end

    subgraph CORE["4. Agent core"]
        ORCH["Orchestrator<br/>Claude Agent SDK or tool-use loop"]
        PLAN["Planner and<br/>specialist sub-agents"]
        STATE["Agent state machine<br/>step budget, checkpoints"]
        WF["Durable workflow engine<br/>long-running tasks"]
    end

    subgraph TOOLS["5. Tool layer"]
        TGW["Tool gateway<br/>policy engine, idempotency,<br/>per-tool rate limits"]
        MCP1["MCP server:<br/>domain read APIs"]
        MCP2["MCP server:<br/>domain write APIs"]
        MCP3["MCP server:<br/>search, documents"]
        HITL["Human-in-the-loop<br/>approval service and queue"]
    end

    subgraph KNOW["6. Knowledge and memory"]
        RAG["RAG service<br/>hybrid search + reranker"]
        VDB[("Vector index")]
        SHORT[("Short-term memory<br/>Redis")]
        LONG[("Long-term memory<br/>profile, preferences")]
        INGEST["Ingestion pipeline<br/>chunk, embed, tag ACLs"]
    end

    subgraph MODEL["7. Model gateway"]
        MGW["Model gateway<br/>retries, token budgets,<br/>prompt caching, cost metering"]
        P1["Primary provider<br/>Claude API"]
        P2["Fallback provider<br/>Claude on a cloud platform,<br/>other region"]
    end

    subgraph DATA["8. Systems of record and events"]
        SOR[("Core systems<br/>EHR, core banking, PSS,<br/>OMS, policy admin")]
        CDC["CDC stream<br/>Debezium / Kafka"]
        BUS["Event bus and queues"]
        AUDIT[("Immutable audit log<br/>WORM storage")]
    end

    subgraph OUT["9. Output path"]
        OG["Output guardrails<br/>grounding, PII leak, schema,<br/>tone, disclaimers"]
    end

    subgraph PLAT["10. Platform"]
        OBS["Observability<br/>OpenTelemetry traces, LLM traces,<br/>metrics, logs, cost"]
        EVAL["Evals<br/>offline gate + online sampling"]
        SEC["Secrets, KMS, IAM,<br/>service mesh mTLS"]
        CICD["CI/CD, feature flags,<br/>canary, prompt registry"]
    end

    CH --> CDN --> GW --> SESS --> IG --> SCACHE
    SCACHE -- "miss" --> ROUTER --> ORCH
    SCACHE -- "hit" --> OG
    ORCH <--> PLAN
    ORCH <--> STATE
    ORCH --> WF
    ORCH <--> TGW
    TGW --> MCP1 & MCP2 & MCP3
    TGW <--> HITL
    MCP1 & MCP2 --> SOR
    MCP3 --> RAG
    ORCH <--> RAG
    RAG <--> VDB
    ORCH <--> SHORT
    ORCH <--> LONG
    ORCH <--> MGW
    MGW --> P1
    MGW -. "on error or overload" .-> P2
    SOR --> CDC --> BUS
    BUS --> INGEST --> VDB
    BUS --> SCACHE
    ORCH --> OG --> SESS
    TGW --> AUDIT
    ORCH -.-> OBS
    MGW -.-> OBS
    OBS --> EVAL
```

### Layer summary

| # | Layer | Key responsibility | Typical technology | Failure if missing |
|---|---|---|---|---|
| 1 | Channels | Meet users where they are | Web, mobile SDKs, contact-center platform | n/a |
| 2 | Edge and access | Identify, authenticate and throttle every caller | CDN/WAF, API gateway (Kong, Apigee, AWS API Gateway, Envoy), OIDC provider | Abuse, runaway cost, impersonation |
| 3 | Safety and efficiency | Stop bad input early, answer repeats cheaply, send work to the right model | Small-model classifiers, embedding cache, router | Prompt injection reaches tools, 3x higher bill |
| 4 | Agent core | Run the plan, act, observe loop with limits | Claude Agent SDK, Messages API tool loop, Temporal for durable workflows | Infinite loops, lost work on crash |
| 5 | Tool layer | Give the agent hands, safely | MCP servers, OPA or Cedar policy engine, approval queue | Excessive agency, duplicate payments |
| 6 | Knowledge and memory | Ground answers in current, permitted data | Vector DB (pgvector, OpenSearch), reranker, Redis | Hallucination, stale or leaked data |
| 7 | Model gateway | One door to every model, with fallback | Internal gateway service, provider SDKs | Outage when one provider fails |
| 8 | Systems of record | Source of truth; push changes out | Domain systems, Kafka, Debezium | Agent acts on stale data |
| 9 | Output path | Check what leaves the system | Classifiers, validators, templates | Harmful, wrong or leaking answers |
| 10 | Platform | See, test, secure and ship everything | OpenTelemetry, eval harness, Vault/KMS, Argo/GitHub Actions | You cannot debug, prove or improve the system |

## 3. Request lifecycle

The sequence below follows one request that needs a tool call with an approval. The numbers match the component deep dives in [02-component-lld.md](02-component-lld.md).

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant GW as API gateway
    participant IG as Input guardrails
    participant SC as Semantic cache
    participant RT as Model router
    participant OR as Orchestrator
    participant MG as Model gateway
    participant TG as Tool gateway
    participant HL as Human approver
    participant SOR as System of record
    participant OG as Output guardrails

    User->>GW: request + access token
    GW->>GW: validate token, rate limit, attach request ID
    GW->>IG: sanitized request
    IG->>IG: detect PII, injection, off-topic
    IG->>SC: safe request
    SC-->>IG: miss
    IG->>RT: classify intent and risk
    RT->>OR: route = balanced tier, risk = medium
    loop until done or step budget reached
        OR->>MG: messages + tools (cached system prompt)
        MG-->>OR: tool_use: create_refund
        OR->>TG: create_refund(order, amount) as the user
        TG->>TG: policy check: amount above auto limit
        TG->>HL: approval request with evidence
        HL-->>TG: approved
        TG->>SOR: execute with idempotency key
        SOR-->>TG: refund id
        TG-->>OR: observation
    end
    OR->>OG: draft answer + citations
    OG->>OG: grounding, PII, schema, tone
    OG-->>User: streamed answer
    Note over OR,SOR: every step is traced and written to the audit log
```

## 4. Building blocks, in the order a request meets them

These are the components every scenario reuses. The full LLD of each is in [02-component-lld.md](02-component-lld.md).

1. **API gateway and auth.** Terminates TLS, validates OIDC tokens, enforces per-user and per-tenant quotas, adds a request ID and strips anything the backend should not trust. The agent never sees raw credentials.
2. **Input guardrails.** Fast checks before any expensive model call: PII and secret detection, prompt-injection and jailbreak classifier, topic allow-list, size limits.
3. **Semantic cache.** Embeds the normalized question and looks up near-duplicates. Only **non-personalized, non-transactional** answers are cached (policies, FAQs). Entries are invalidated by CDC events when the source changes.
4. **Data freshness and CDC.** Change data capture streams every change in the systems of record into the event bus, so the RAG index, cache and agent memory never serve stale facts. Transactional facts (balances, seat maps, eligibility) are always read live through tools, never from the index.
5. **Human in the loop (HITL).** A policy decides which actions the agent may take alone, which need the user's confirmation and which need a staff approver. Approvals are asynchronous and durable.
6. **Model router and orchestrator.** The router sends each request to the cheapest model tier that can handle it. The orchestrator runs the agent loop with a step budget, token budget and timeout, and checkpoints state so work survives a crash.
7. **Fallback provider.** The model gateway retries with backoff, then fails over to a second region or a second platform serving the same model family, then degrades gracefully (smaller model, cached answer, or human handoff).
8. **Observability and monitoring.** Every request produces a trace that links gateway, guardrails, each model call, each tool call and the final answer, with token counts and cost. Online evaluators sample live traffic for quality.

## 5. Deployment topology

```mermaid
flowchart TB
    subgraph GLOBAL["Global"]
        DNS["Geo DNS / global load balancer"]
    end
    subgraph R1["Region A (active)"]
        K1["Kubernetes cluster<br/>gateway, orchestrator, MCP servers,<br/>guardrails, router"]
        D1[("Postgres primary<br/>Redis, vector index")]
        Q1["Kafka / queues"]
    end
    subgraph R2["Region B (active)"]
        K2["Kubernetes cluster"]
        D2[("Postgres replica<br/>Redis, vector index")]
        Q2["Kafka / queues"]
    end
    subgraph LLM["Model providers"]
        A1["Claude API"]
        A2["Claude on cloud platform<br/>second region"]
    end
    DNS --> K1 & K2
    K1 --> D1
    K2 --> D2
    D1 <-. "replication" .-> D2
    Q1 <-. "mirroring" .-> Q2
    K1 --> A1
    K1 -. "fallback" .-> A2
    K2 --> A2
    K2 -. "fallback" .-> A1
```

Regulated scenarios pin data to a region (data residency) and choose providers and regions that their contracts cover. The scenario `scale-1m.md` files describe each domain's topology.

## 6. Non-functional requirements template

Every scenario fills in this table for its own domain.

| Area | Question to answer | Example target |
|---|---|---|
| Availability | What breaks if the agent is down? Is there a manual path? | 99.9% for the agent, 99.99% for the human fallback path |
| Latency | Time to first token and to final answer, p50 and p95 | First token under 1.5 s, final answer under 8 s p95 |
| Throughput | Average and peak requests per second | 1M/day = 11.6 RPS average; peak = 4x to 25x |
| Accuracy | Which eval metrics gate a release? | Task success at least 90%, zero critical policy violations |
| Safety | What must never happen? | No money moved without strong authentication |
| Privacy | Which data may reach the model, logs, cache? | PHI and card numbers never in logs or cache |
| Cost | Budget per request and per day | Under $0.03 per request blended |
| Compliance | Which laws and standards apply? | HIPAA, PCI DSS, GDPR, EU AI Act |
| Recovery | RPO and RTO for state and audit data | RPO 5 min, RTO 30 min |
