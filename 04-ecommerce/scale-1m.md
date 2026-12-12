# E-commerce: Scaling to 1 Million Requests a Day

Builds on the shared [scaling chapter](../00-reference-architecture/04-scaling-to-1m-requests.md). Numbers come from `python3 tools/capacity_calculator.py ecommerce`.

**See also:** [Visual guide](visual-guide.md) · [Starter code](../implementations/domains/ecommerce/README.md)

![Scaling to 1M requests a day, animated](../assets/scale-1m.svg)

## 1. Traffic profile

- **Mix:** 70% shopping assistant (discovery, product questions), 25% order support, 5% seller assistant.
- **Peak:** flash-sale start or Black Friday: **25x average** within one minute; elevated for hours.
- **High repetition:** many shoppers ask the same policy and shipping questions, so the cache hit rate is the highest of the five scenarios.

## 2. Capacity and cost

| Metric | Value |
|---|---|
| Requests per day | 1,000,000 |
| Average RPS | 11.6 |
| Peak factor | 25x |
| Peak RPS | 289 |
| p95 end-to-end latency budget | 6 s |
| Concurrent sessions at peak (Little's law) | 1,736 |
| Orchestrator pods at peak (50 sessions/pod, 1.5x headroom) | 53 |
| Blended LLM cost per request | $0.0135 |
| LLM cost per day (routed + cached) | $13,504 |
| LLM cost per day if everything ran on the balanced loop | $33,880 |

| Route | Share of traffic | LLM cost per request on this route |
|---|---|---|
| Semantic cache hit (shipping, returns policy) | 25% | $0.0000 |
| Product discovery on small tier | 45% | $0.0011 |
| Order support / returns loop on balanced tier | 29% | $0.0336 |
| Complex dispute on frontier tier | 1% | $0.2976 |

| Model tier | LLM calls/s at peak | Input tokens/min at peak | Output tokens/min at peak |
|---|---|---|---|
| claude-haiku-5-5 | 839 | 210.1 M | 8.33 M |
| claude-sonnet-5-5 | 260 | 156.2 M | 7.03 M |
| claude-fable-5-2 | 3 | 6.9 M | 0.43 M |

**Reading the numbers:** routing and caching cut the daily bill by 60% compared with running everything on the balanced loop. At peak the small tier makes over 800 calls a second, so small-tier rate limits and latency matter as much as the big model's.

## 3. Scaling design decisions

| Decision | Reason |
|---|---|
| **Pre-warm the cache** before a sale with the sale's FAQ (start time, limits, shipping cut-offs) | Highest-volume questions never reach a model |
| **Review summaries precomputed in batch** | Removes the most token-heavy step from the interactive path |
| **Search and pricing services scaled independently** with their own caches | They serve the website too; the assistant must not overload them |
| **Guest users on small tier only** with tight budgets | Anonymous traffic is the most likely to be bots |
| **Waiting room** at sale start | Admission control protects checkout, which matters more than chat |
| **Order support** on its own bulkhead | Post-sale "where is my order" surge must not block discovery, and the other way round |

## 4. Priority classes

| Priority | Traffic | Under overload |
|---|---|---|
| P0 | Checkout-blocking issues, payment problems, safety recalls | Never shed |
| P1 | Order support, returns, logged-in shopping | Kept; complex comparisons may be simplified |
| P2 | Guest browsing questions, seller assistant | Cache + small tier; queued or shed |
| Batch | Enrichment, review summaries | Paused during sale peaks |

## 5. Failover

| Failure | Behavior |
|---|---|
| Model provider degraded | Assistant falls back to classic search results with filters; order status by template |
| Pricing service slow | Assistant does not quote prices; links to product page |
| Search index lag | Stock and price still live; stale descriptions acceptable for minutes |
| Region loss | Active-active; carts and sessions replicated |

## 6. SLOs

| SLI | Target |
|---|---|
| First token | under 1 s p95 |
| Turn completion | under 6 s p95 |
| Price and stock consistency with pricing service | 100% |
| Cache hit rate during sale | at least 30% |
| Checkout impact from assistant load | none (separate capacity) |
