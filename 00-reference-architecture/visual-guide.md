# Reference architecture: visual guide

**Files in this section:** [Reference architecture](README.md) · [Prototype to production](01-prototype-to-production.md) · [Component LLD](02-component-lld.md) · [Security and guardrails](03-security-and-guardrails.md) · [Scaling to 1M requests](04-scaling-to-1m-requests.md) · Visual guide (this file)

This page teaches the shared architecture with pictures. Every animated picture is a plain SVG file in [`assets/`](../assets), made by [`tools/gen_visuals.py`](../tools/gen_visuals.py). They play on GitHub, in a browser, and in most slide tools. Change the data in the script and run it again to make your own versions.

A suggested order for a class: pictures 1 to 3 first (what an agent is and how a request flows), then 4 to 8 (one building block each), then 9 and 10 (scale and code).

## 1. The agent loop

![The agent loop](../assets/agent-loop.svg)

An agent is a model that runs in a loop: it thinks about the next step, acts by calling a tool, and observes the result. The loop ends when the goal is met, when a person must decide, or when a step or token budget runs out. Guardrails wrap every turn, not just the first one.

**Ask the class:** what could go wrong if the loop had no budget? (Answer: a confused agent can loop forever and spend without limit.)

## 2. The life of one request

![The life of one request](../assets/request-lifecycle.svg)

The same ten stops appear in every scenario. The cheap checks come first (gateway, guardrails, cache), so most bad or simple requests never reach an expensive model.

## 3. From prototype to production

![Prototype to production](../assets/prototype-to-production.svg)

Each stage adds controls, and each gate has a checklist in [01-prototype-to-production.md](01-prototype-to-production.md). Teams fail when they jump from stage 0 to stage 3.

```mermaid
timeline
  title What gets added at each stage
  Stage 0 Prototype : Notebook agent : 3 to 5 tools : Fake data
  Stage 1 Pilot : Login and logging : Offline evals : Humans review every answer
  Stage 2 Production : API gateway and guardrails : Tool gateway and HITL : Router, cache and fallback : SLOs and on-call
  Stage 3 Scale 1M per day : Autoscaling and queues : Cost per request tuning : Multi-region failover
```

## 4. Guardrails as layers

![Defence in depth](../assets/guardrail-layers.svg)

No single check is enough. Each layer is built for one kind of threat, and a threat that slips past one layer meets the next.

```mermaid
flowchart LR
  T1["Bot flood"] -.stopped by.-> L1["Edge and identity"]
  T2["Prompt injection"] -.stopped by.-> L2["Input guardrails"]
  T3["Over-limit action"] -.stopped by.-> L3["Policy and tool gateway"]
  T4["Risky but valid action"] -.paused by.-> L4["Human approval"]
  T5["Data leak in answer"] -.stopped by.-> L5["Output guardrails"]
  T6["Slow drift in quality"] -.caught by.-> L6["Evals and monitoring"]
  classDef threat fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
  classDef layer fill:#e0f2fe,stroke:#0284c7,color:#0c4a6e
  class T1,T2,T3,T4,T5,T6 threat
  class L1,L2,L3,L4,L5,L6 layer
```

## 5. Semantic cache

![Semantic cache](../assets/semantic-cache.svg)

Similar questions like "what time do you open?" and "opening hours?" get the same approved answer without a model call. Only non-personal answers are cached.

```mermaid
flowchart TD
  Q["New question"] --> E["Make an embedding"]
  E --> P{"Contains personal data?"}
  P -- "yes" --> M["Skip cache, go to agent"]
  P -- "no" --> S{"Similar cached answer<br/>score >= 0.92, same locale,<br/>not expired?"}
  S -- "yes" --> H["Return cached answer"]
  S -- "no" --> M
  M --> A["Agent answers"] --> C{"Answer is non-personal<br/>and approved type?"}
  C -- "yes" --> W["Store in cache with TTL"]
  C -- "no" --> R["Return only"]
```

## 6. Model router

![Model router](../assets/model-router.svg)

The router reads intent, risk and the router's own confidence, then picks the cheapest model tier that can do the job.

```mermaid
pie showData
  title Example traffic mix across tiers
  "Semantic cache (no model)" : 18
  "Small tier" : 42
  "Balanced tier" : 38
  "Frontier tier" : 2
```

## 7. Fallback when a model provider fails

![Model gateway with fallback](../assets/fallback.svg)

```mermaid
stateDiagram-v2
  [*] --> Closed
  Closed --> Open: error rate over 20 percent for 30 s
  Open --> HalfOpen: after 60 s cool-down
  HalfOpen --> Closed: test requests succeed
  HalfOpen --> Open: test requests fail
  note right of Open: all traffic goes to the fallback region or provider
```

This is a circuit breaker. While it is open, the gateway stops sending traffic to the failing provider and uses the fallback.

## 8. Human in the loop

![HITL levels](../assets/hitl-levels.svg)

```mermaid
sequenceDiagram
  autonumber
  participant A as Agent
  participant P as Policy engine
  participant Q as Approval queue
  participant H as Human approver
  participant T as Tool gateway
  A->>P: wants to issue_refund for 450
  P-->>A: needs approval, level L3
  A->>Q: create approval request with summary and evidence
  Q->>H: notify approver
  H-->>Q: approve
  Q-->>A: approved by staff member 1042
  A->>T: issue_refund with idempotency key
  T-->>A: done, refund id R-778
```

## 9. Scaling to 1 million requests a day

![Scaling to 1M requests](../assets/scale-1m.svg)

Every domain has the same daily volume but a very different peak. A storm or a flash sale can make the peak 20 to 25 times the average.

```mermaid
xychart-beta
  title "Peak requests per second at 1M requests a day"
  x-axis [Healthcare, Banking, Airline, E-commerce, Insurance]
  y-axis "Requests per second" 0 --> 300
  bar [46, 69, 231, 289, 174]
```

```mermaid
xychart-beta
  title "Where the time goes in one balanced-tier request (milliseconds)"
  x-axis ["Gateway", "Input guard", "Cache", "Router", "Model 1", "Tool 1", "Model 2", "Tool 2", "Model 3", "Output guard", "Trace"]
  y-axis "Milliseconds" 0 --> 2000
  bar [40, 120, 30, 150, 1800, 300, 1500, 300, 1400, 250, 60]
```

Model calls are most of the time. That is why the router, the cache and a small step budget matter so much for latency and cost.

## 10. From picture to code

![Starter code map](../assets/code-map.svg)

Each box in the pictures above is one small Python file in [`implementations/agentcore`](../implementations/README.md). Students can read the file next to the picture, run it offline, then extend it with Claude Code.

```mermaid
classDiagram
  class Agent {
    +run(user_text) AgentResult
    -max_steps
    -max_tokens
  }
  class InputGuard {
    +check(text) GuardResult
  }
  class OutputGuard {
    +check(text) GuardResult
  }
  class Router {
    +route(text) Route
  }
  class SemanticCache {
    +get(text)
    +put(text, answer)
  }
  class ToolRegistry {
    +to_api() list
    +execute(name, input) ToolOutcome
  }
  class Policy {
    +decide(tool, input) Decision
  }
  class ApprovalQueue {
    +request(tool, input, reason) Approval
  }
  class AuditLog {
    +event(kind, data)
  }
  Agent --> InputGuard
  Agent --> Router
  Agent --> SemanticCache
  Agent --> ToolRegistry
  Agent --> OutputGuard
  ToolRegistry --> Policy
  ToolRegistry --> ApprovalQueue
  Agent --> AuditLog
```
