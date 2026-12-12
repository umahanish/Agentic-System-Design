# 01. From Prototype to Production

Most agent projects die between the demo and the first real user. This chapter describes four maturity stages, what changes architecturally at each, and the **readiness gate** a team must pass before moving on. Every domain scenario follows these stages.

![The four maturity stages, animated](../assets/prototype-to-production.svg)

More pictures: [visual guide](visual-guide.md) · Code: [starter code](../implementations/README.md)

```mermaid
flowchart LR
    S0["Stage 0<br/>Prototype<br/>days"] --> G1{"Gate 1<br/>Is it useful?"}
    G1 --> S1["Stage 1<br/>Pilot / MVP<br/>weeks"] --> G2{"Gate 2<br/>Is it safe?"}
    G2 --> S2["Stage 2<br/>Production v1<br/>months"] --> G3{"Gate 3<br/>Can it scale?"}
    G3 --> S3["Stage 3<br/>Scale<br/>1M requests/day"]
```

## Stage 0: Prototype

**Goal:** prove the agent can do the task at all.

```mermaid
flowchart LR
    DEV["Developer laptop<br/>or notebook"] --> AG["Single agent loop<br/>one system prompt"]
    AG <--> LLM["Claude API<br/>one API key in .env"]
    AG <--> T["3 to 5 tools<br/>mock or sandbox APIs"]
    AG <--> DOCS["A folder of documents<br/>naive RAG or long context"]
```

| Aspect | Prototype choice | Why it is fine now | Why it breaks later |
|---|---|---|---|
| Identity | None, or one shared test user | Speed | No per-user permissions |
| Model | One balanced or frontier model for everything | Find the quality ceiling first | Cost at scale |
| Tools | Direct function calls to sandbox APIs | Fast iteration | No policy, no audit, no idempotency |
| Knowledge | Stuff documents into context, or a simple vector store | Few documents | Stale data, no access control |
| State | In memory | Single process | Lost on crash, cannot scale out |
| Evaluation | Eyeballing 20 examples | Discovery | Regressions go unnoticed |
| Security | None | Synthetic data only | Never use real customer data here |

**Typical code shape (illustrative pseudocode):**

```python
# Stage 0: a plain tool-use loop. Good for learning, not for production.
messages = [{"role": "user", "content": user_goal}]
for step in range(10):                       # even a prototype needs a step limit
    response = llm.create(model=BALANCED_MODEL, system=SYSTEM_PROMPT,
                          tools=TOOLS, messages=messages)
    messages.append({"role": "assistant", "content": response.content})
    if response.stop_reason != "tool_use":
        break
    results = [run_tool(block) for block in response.content if block.type == "tool_use"]
    messages.append({"role": "user", "content": results})   # all results in one message
```

**Gate 1: Is it useful?**

- [ ] A written task definition: what the agent does, and what it must never do
- [ ] A first eval set of 50 to 100 realistic cases with expected outcomes, including failure cases
- [ ] Task success rate on that set meets the business bar (for example 80%)
- [ ] A domain expert has reviewed 20 full transcripts
- [ ] A rough cost per task and latency per task are measured
- [ ] Decision recorded: agent, workflow or single call? (choose the simplest that works)

## Stage 1: Pilot / MVP

**Goal:** real users from a friendly group, real data in a controlled way, everything observable.

```mermaid
flowchart LR
    U["Pilot users<br/>internal or opt-in"] --> GW["API gateway<br/>SSO / OIDC"]
    GW --> SVC["Agent service<br/>container, stateless"]
    SVC <--> LLM["Claude API<br/>key in secrets manager"]
    SVC <--> MCP["MCP servers<br/>read tools on real APIs,<br/>write tools behind confirmation"]
    SVC <--> PG[("Postgres<br/>sessions, transcripts")]
    SVC <--> VDB[("Vector index<br/>with document ACLs")]
    SVC --> OBS["Tracing and logs<br/>PII redacted"]
    SVC --> IG["Basic guardrails<br/>PII redaction, injection check"]
```

| Aspect | What changes from Stage 0 |
|---|---|
| Identity | Users sign in; every tool call carries the user's identity and scopes |
| Tools | Tools move into MCP servers; reads are real, writes require the user to confirm |
| Knowledge | Ingestion pipeline with access-control tags on each chunk; scheduled refresh |
| State | Sessions persisted in Postgres and Redis; service is stateless and restartable |
| Guardrails | PII redaction before logging, prompt-injection classifier, topic filter |
| Observability | Distributed tracing of every model and tool call, token and cost metrics |
| Evaluation | Eval set grows to 300+, run in CI on every prompt or tool change |
| Process | Feedback buttons, weekly transcript review with domain experts |

**Gate 2: Is it safe?**

- [ ] Threat model done (see [security and guardrails](03-security-and-guardrails.md)); OWASP LLM Top 10 reviewed
- [ ] Red-team exercise: prompt injection (direct and indirect), data exfiltration, excessive agency, jailbreaks
- [ ] Every write tool has a policy, an idempotency key and an audit record
- [ ] Human-in-the-loop rules signed off by the business owner and compliance
- [ ] Privacy review: data map of what reaches the model, logs, cache and vendors; contracts in place (for example a BAA or DPA)
- [ ] Eval gate: zero critical safety failures, task success at or above target
- [ ] Incident runbook and a kill switch that turns the agent off and routes users to the manual path

## Stage 2: Production v1

**Goal:** general availability for one market, with SLOs, on-call and compliance evidence.

Adds, relative to Stage 1:

| Area | Additions |
|---|---|
| Edge | WAF, bot protection, per-user and per-tenant quotas, abuse detection |
| Guardrails | Full input and output guardrail chain; grounding checks with citations; domain policy engine |
| HITL | Approval service with queues, SLAs and escalation; staff console |
| Reliability | Retries with jitter, circuit breakers, timeouts on every hop, durable workflows for long tasks |
| Model gateway | Single egress for all model calls; prompt caching; token budgets; second region or platform as fallback |
| Data | CDC from systems of record to keep the index and cache fresh |
| Release | Prompt and tool registry with versions; canary releases with automatic rollback on eval or SLO regression |
| Operations | SLOs and error budgets, on-call rotation, dashboards per intent |
| Compliance | Immutable audit log, retention policy, model risk documentation, access reviews |

**Gate 3: Can it scale?**

- [ ] Load test at 2x the expected peak with realistic intent mix; p95 latency within SLO
- [ ] Model provider rate limits confirmed for peak tokens per minute, with a fallback path tested
- [ ] Chaos tests: provider outage, tool outage, region loss, cache loss; graceful degradation verified
- [ ] Cost per request within budget at peak mix; cost alerts in place
- [ ] Router and cache measured: share of traffic on each tier, cache hit rate, quality per tier
- [ ] Online evaluation sampling live traffic with alerting on quality drift

## Stage 3: Scale (1M requests a day)

**Goal:** serve about 1M requests a day across regions with peaks of 4x to 25x, at a controlled cost.

| Area | Additions |
|---|---|
| Capacity | Horizontal autoscaling on concurrent sessions and queue depth, not CPU; pre-warming before known peaks |
| Traffic shaping | Priority queues (for example rebooking before marketing), load shedding of low-value work, admission control |
| Cost | Model routing across three tiers, semantic cache, prompt caching, batch processing for offline work |
| Resilience | Active-active regions, multi-platform model access, bulkheads per domain, regional data residency |
| Quality | Continuous evaluation, A/B testing of prompts and models, drift detection |
| Governance | Model inventory, periodic bias and fairness reviews where required, regulator-ready evidence packs |

See [04-scaling-to-1m-requests.md](04-scaling-to-1m-requests.md) for the capacity math.

## What changes, stage by stage

| Concern | Stage 0 | Stage 1 | Stage 2 | Stage 3 |
|---|---|---|---|---|
| Users | Developer | Tens to hundreds | One market | Millions, multi-region |
| Requests/day | Tens | Thousands | 100K | 1M+ |
| Model use | One model | One model, cached prompt | Two tiers + fallback | Three tiers, router, cache |
| Tools | Functions | MCP, reads live | MCP + policy + HITL | + rate limits, bulkheads |
| State | Memory | Postgres/Redis | + durable workflows | + multi-region replication |
| Guardrails | None | Basic | Full chain | + adaptive, per-tenant |
| Evals | Eyeball | CI eval set | Gate + canary | + online, A/B |
| Observability | Print | Traces | SLOs, on-call | + cost and quality per intent |

## Common anti-patterns on the road to production

1. **The god agent.** One agent with 60 tools and a 20-page prompt. Split by domain and permission level instead.
2. **LLM arithmetic.** Letting the model compute refunds, doses or premiums. Use a deterministic tool and have the model explain the result.
3. **Trusting retrieved text.** Treating documents, emails or product reviews as instructions. They are data; see indirect prompt injection.
4. **Caching personal answers.** A semantic cache that returns one customer's balance to another. Cache only non-personalized content.
5. **No step budget.** Agents that loop for 200 steps because a tool keeps failing.
6. **Shared service account.** Tools that run with a super-user identity instead of the end user's scoped token.
7. **Evals as an afterthought.** Shipping prompt changes without a regression suite.
