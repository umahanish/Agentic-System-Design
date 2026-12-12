# Banking: Scaling to 1 Million Requests a Day

Builds on the shared [scaling chapter](../00-reference-architecture/04-scaling-to-1m-requests.md). Numbers come from `python3 tools/capacity_calculator.py banking`.

**See also:** [Visual guide](visual-guide.md) · [Starter code](../implementations/domains/banking/README.md)

![Scaling to 1M requests a day, animated](../assets/scale-1m.svg)

## 1. Traffic profile

- **Mix:** 75% customer servicing (balances, transactions, cards), 15% payments and disputes, 10% fraud and AML copilots.
- **Peak:** payday and month-end mornings (9 am) and evenings (6 pm): **6x average**.
- **Tight latency:** banking users expect app-like speed; p95 budget is 8 s.

## 2. Capacity and cost

| Metric | Value |
|---|---|
| Requests per day | 1,000,000 |
| Average RPS | 11.6 |
| Peak factor | 6x |
| Peak RPS | 69 |
| p95 end-to-end latency budget | 8 s |
| Concurrent sessions at peak (Little's law) | 556 |
| Orchestrator pods at peak (50 sessions/pod, 1.5x headroom) | 17 |
| Blended LLM cost per request | $0.0222 |
| LLM cost per day (routed + cached) | $22,160 |
| LLM cost per day if everything ran on the balanced loop | $33,880 |

| Route | Share of traffic | LLM cost per request on this route |
|---|---|---|
| Semantic cache hit (rates, branch hours, how-to) | 20% | $0.0000 |
| Balance / transactions on small tier | 40% | $0.0008 |
| Servicing and payments loop on balanced tier | 38% | $0.0336 |
| Fraud / AML case reasoning on frontier tier | 2% | $0.4396 |

| Model tier | LLM calls/s at peak | Input tokens/min at peak | Output tokens/min at peak |
|---|---|---|---|
| claude-haiku-5-5 | 194 | 40.0 M | 1.50 M |
| claude-sonnet-5-5 | 83 | 50.0 M | 2.25 M |
| claude-fable-5-2 | 1 | 5.0 M | 0.33 M |

**Reading the numbers:** the frontier tier serves only 2% of requests but about 40% of cost, because AML cases carry 60K-token contexts. Those cases are not latency-sensitive, so they move to an async queue and, for nightly backlog reviews, the batch API.

**Further saving:** balance and transaction lookups do not need a model at all. Answering them with a template after intent detection removes most of the small-tier cost on that route.

## 3. Scaling design decisions

| Decision | Reason |
|---|---|
| **Structured intents bypass the agent** (balance, last 5 transactions) | Template + tool call; sub-second, almost free |
| Payment orchestration is a separate, horizontally scaled service with its own SLO | Money movement must not depend on agent capacity |
| Card-freeze **fast lane** with reserved capacity | Protective action during fraud spikes |
| Core banking reads via a **read cache** with short TTL for non-balance data (payee lists, product info) | Mainframe-based cores have strict throughput limits |
| Copilot workloads in a separate bulkhead and node pool | Analyst work never competes with customer chat |
| Pre-scale on known calendar peaks (payday, month-end, tax deadline) | Scheduled scaling 60 minutes before |

## 4. Priority classes

| Priority | Traffic | Under overload |
|---|---|---|
| P0 | Card freeze, fraud reports, scam interruption | Never shed |
| P1 | Payments, disputes, servicing | Kept; complex servicing may fall back to callback |
| P2 | Product questions, statement explanations | Cache and small tier only; shed if necessary |
| Async | AML reviews, nightly fraud summaries | Queue / batch |

## 5. Failover

| Failure | Behavior |
|---|---|
| Model provider unavailable | Structured intents and card freeze keep working without a model; complex servicing shows app menus and offers a callback |
| Core banking degraded | Read-only mode: show last known balance with timestamp; block payment intents |
| SCA service down | No payments (fail closed); clear message to customer |
| Region loss | Active-active; payment intents are idempotent so in-flight payments are reconciled, not duplicated |

## 6. SLOs

| SLI | Target |
|---|---|
| Servicing first token | under 1 s p95 |
| Turn completion | under 8 s p95 |
| Payment intent to executed (after SCA) | under 3 s p95 |
| Card freeze end to end | under 2 s p99 |
| Wrong amount or payee executed | 0 |
