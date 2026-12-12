# 04. Scaling to 1 Million Requests a Day

"1 million requests" sounds big, but averaged over a day it is only **11.6 requests per second**. Agentic systems are hard to scale for different reasons than web apps:

![Scaling to 1M requests a day, animated](../assets/scale-1m.svg)

More pictures: [visual guide](visual-guide.md) · Code: [starter code](../implementations/README.md) · Next: [production readiness, and growing to 2M and 5M](05-production-readiness.md)

1. Each request is **long-lived** (seconds to minutes), so **concurrency**, not RPS, sizes the fleet.
2. Each request makes **several model calls**, so **tokens per minute** against provider rate limits is usually the first bottleneck.
3. Each model call **costs money**, so the architecture must make most requests cheap.
4. Traffic is **spiky**: an airline storm or a flash sale can bring 20x to 25x the average.

## 1. The capacity formulas

| Quantity | Formula | Example (banking) |
|---|---|---|
| Average RPS | requests per day / 86,400 | 1,000,000 / 86,400 = 11.6 |
| Peak RPS | average RPS x peak factor | 11.6 x 6 = 69 |
| Concurrent sessions | peak RPS x p95 latency (Little's law) | 69 x 8 s = 556 |
| Orchestrator pods | concurrency / sessions per pod x headroom | 556 / 50 x 1.5 = 17 |
| LLM calls per second | peak RPS x average calls per request (per tier) | see calculator |
| Tokens per minute | calls per second x tokens per call x 60 | see calculator |
| Cost per day | sum over routes of share x calls x token prices | see calculator |

Run [`tools/capacity_calculator.py`](../tools/capacity_calculator.py) to reproduce or change every number.

## 2. All five scenarios at a glance

Numbers below come from the calculator with illustrative prices. "Routed + cached" uses the semantic cache and three model tiers; the last column shows the same traffic if every request ran on the balanced agent loop.

| Scenario | Peak factor | Peak RPS | p95 budget | Concurrent sessions | Orchestrator pods | LLM cost/request | LLM cost/day routed + cached | LLM cost/day all on balanced loop |
|---|---|---|---|---|---|---|---|---|
| Healthcare | 4x | 46 | 15 s | 694 | 21 | $0.0464 | $46,438 | $75,280 |
| Banking | 6x | 69 | 8 s | 556 | 17 | $0.0222 | $22,160 | $33,880 |
| Airline | 20x | 231 | 10 s | 2,315 | 70 | $0.0260 | $25,951 | $47,880 |
| E-commerce | 25x | 289 | 6 s | 1,736 | 53 | $0.0135 | $13,504 | $33,880 |
| Insurance | 15x | 174 | 20 s | 3,472 | 105 | $0.0647 | $64,676 | $90,780 |

Teaching points:

- The **peak factor** and **latency budget**, not the daily total, decide fleet size. Insurance needs 6x the pods of banking for the same daily volume.
- **Routing and caching** cut the bill by 30% to 60%. E-commerce benefits most because most of its traffic is simple discovery.
- Rare frontier-tier calls (1% to 4% of traffic) are a large share of cost; guard them with clear escalation criteria.

## 3. Where the bottlenecks are

```mermaid
flowchart LR
    A["Edge and gateway<br/>easy: stateless"] --> B["Guardrails and router<br/>small-tier calls/s"]
    B --> C["Orchestrator<br/>concurrency, memory"]
    C --> D["Model provider<br/>tokens per minute,<br/>usually the first limit"]
    C --> E["Systems of record<br/>legacy APIs, often<br/>the second limit"]
    C --> F["Vector search<br/>queries/s, p95"]
```

| Bottleneck | Symptom | Fix |
|---|---|---|
| Provider tokens per minute | 429 responses, rising latency | Prompt caching, routing to smaller tiers, higher rate-limit tier, multi-region and multi-platform spread, queue low-priority work |
| Legacy system of record | Tool timeouts | Read replicas, response caching of reference data, bulkheads, async writes via queue |
| Orchestrator memory | OOM kills with long contexts | Context summarization, limit concurrent sessions per pod, stream tool results to blob storage |
| Vector search | p95 retrieval above 200 ms | Replicas, pre-filtering, smaller top-k before rerank |
| Human approvers | Approval SLA misses during peaks | Raise auto-limits during declared events, more staff, priority queues |

## 4. Autoscaling

Scale on the signal that actually saturates:

| Component | Scale signal | Notes |
|---|---|---|
| Gateway, guardrail services | RPS, CPU | Standard HPA |
| Orchestrator | **Active sessions per pod** (custom metric), queue depth | KEDA on queue depth for async work; CPU is misleading because agents mostly wait on I/O |
| MCP servers | In-flight requests, p95 latency | Bulkhead per downstream system |
| Workers (ingestion, batch) | Queue lag | Scale to zero off-peak |
| Vector DB | QPS, p95 | Read replicas |

**Pre-warm before known peaks** (payday, Black Friday, a forecast storm): scale out pods and confirm provider capacity 30 to 60 minutes ahead, because cold starts and rate-limit tier changes are slower than the spike.

## 5. Rate limiting and admission control

```mermaid
flowchart TB
    R["Incoming request"] --> U{"Per-user bucket<br/>ok?"}
    U -- "no" --> R429["429, retry later"]
    U -- "yes" --> T{"Per-tenant quota<br/>ok?"}
    T -- "no" --> R429
    T -- "yes" --> P{"Priority class"}
    P -- "P0 safety, money,<br/>travel disruption" --> Q0["Fast lane"]
    P -- "P1 servicing" --> Q1["Standard lane"]
    P -- "P2 browsing, marketing" --> Q2["Best-effort lane<br/>shed first under load"]
    Q0 & Q1 & Q2 --> AC{"Global token<br/>headroom?"}
    AC -- "low" --> SHED["Shed P2, async P1,<br/>keep P0"]
    AC -- "ok" --> GO["Run agent"]
```

## 6. Cost levers, in order

1. **Do not call the model at all**: semantic cache, deterministic answers for structured lookups (a status lookup can be a template).
2. **Prompt caching**: stable system prompt and tool definitions at the start of every request; cache reads cost a fraction of normal input.
3. **Route to the smallest tier that passes evals**: small tier for classification and simple answers.
4. **Keep context small**: retrieve 5 to 8 chunks, not 30; summarize long conversations; tools return only needed fields.
5. **Fewer steps**: better tool design (one `get_trip_summary` instead of five lookups) cuts calls per request.
6. **Batch** anything offline (enrichment, evaluation, summarization) at batch pricing.
7. **Effort control**: use lower reasoning effort on routine routes and higher effort only where evals show a gain.

Always measure **cost per completed task**, not per call: a cheaper model that needs two extra turns is not cheaper.

## 7. Failover and degradation

| Failure | Detection | Response |
|---|---|---|
| Primary model provider errors or overload | Error rate, latency, 429s | Retry with backoff -> same model in another region or platform -> smaller tier for low-risk intents -> templated answer + human |
| Region loss | Health checks | Global load balancer shifts traffic; sessions resume from replicated checkpoints |
| Tool / system of record down | Circuit breaker | Agent tells the user what it cannot do now, offers a callback or async completion |
| Vector index down | Errors | Fall back to keyword search; disable intents that need retrieval |
| Guardrail service down | Errors | **Fail closed** for high-risk intents, fail open with sampling for low-risk FAQ |
| Approval queue backlog | SLA breach | Notify users with honest wait times; never auto-approve because of backlog |

## 8. SLOs

| SLI | Target (example) |
|---|---|
| Availability of agent endpoint | 99.9% monthly |
| Time to first token, p95 | under 2 s |
| Turn completion, p95 | per scenario latency budget |
| Task success (online eval sample) | at least 90% |
| Critical policy violations | 0 |
| Fallback rate | under 5% outside incidents |
| CDC freshness lag | under 60 s |

Error budgets govern release speed: if the quality or latency budget is burned, freeze prompt and model changes until fixed.

## 9. Load and resilience testing

1. **Replay** a sanitized day of production traffic at 1x, then compress it to reproduce the peak factor.
2. Use **mock model endpoints** with realistic latency distributions for fleet tests, then a smaller **live test** to validate provider limits and real latency.
3. **Chaos tests**: kill pods mid-turn (checkpoint resume), inject 429s and 5xx from the model gateway, slow down a system of record, drop a region.
4. Verify **no duplicate side effects** after retries (idempotency).
5. Track cost during the load test and compare with the calculator forecast.
