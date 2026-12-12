# Airline: Scaling to 1 Million Requests a Day

Builds on the shared [scaling chapter](../00-reference-architecture/04-scaling-to-1m-requests.md). Numbers come from `python3 tools/capacity_calculator.py airline`.

**See also:** [Visual guide](visual-guide.md) · [Starter code](../implementations/domains/airline/README.md)

![Scaling to 1M requests a day, animated](../assets/scale-1m.svg)

## 1. Traffic profile

- **Normal day:** steady servicing traffic with morning and evening bumps (2x to 3x).
- **IROPS day:** a hub disruption produces **20x average** within 15 minutes, concentrated on rebooking.
- **Long tail:** most IROPS traffic is from a few hundred thousand passengers asking similar questions within a few hours.

The sizing below uses the IROPS peak, because that is the day that matters.

## 2. Capacity and cost

| Metric | Value |
|---|---|
| Requests per day | 1,000,000 |
| Average RPS | 11.6 |
| Peak factor | 20x |
| Peak RPS | 231 |
| p95 end-to-end latency budget | 10 s |
| Concurrent sessions at peak (Little's law) | 2,315 |
| Orchestrator pods at peak (50 sessions/pod, 1.5x headroom) | 70 |
| Blended LLM cost per request | $0.0260 |
| LLM cost per day (routed + cached) | $25,951 |
| LLM cost per day if everything ran on the balanced loop | $47,880 |

| Route | Share of traffic | LLM cost per request on this route |
|---|---|---|
| Semantic cache hit (baggage allowance, policies) | 15% | $0.0000 |
| Status and check-in on small tier | 45% | $0.0008 |
| Rebooking / servicing loop on balanced tier | 38% | $0.0476 |
| Complex itinerary repair on frontier tier | 2% | $0.3607 |

| Model tier | LLM calls/s at peak | Input tokens/min at peak | Output tokens/min at peak |
|---|---|---|---|
| claude-haiku-5-5 | 671 | 155.6 M | 5.42 M |
| claude-sonnet-5-5 | 366 | 263.3 M | 10.97 M |
| claude-fable-5-2 | 5 | 13.9 M | 0.83 M |

**Reading the numbers:** at the IROPS peak the balanced tier needs about 263M input tokens per minute. That exceeds what most organizations can draw from one provider region, so the design must **reduce tokens per request** during IROPS and **spread load** across regions and platforms.

## 3. IROPS scaling playbook

| Lever | Effect |
|---|---|
| **Proactive push with precomputed options** | Many passengers accept an option with one tap; no agent loop needed (template + tool) |
| **IROPS-specific cache entries** | "Why was my flight cancelled?", "Am I entitled to a hotel?" answered from cache with the official statement and engine output |
| **Shorter agent loop** | Rebooking agent in IROPS mode receives precomputed options in context: 2 calls instead of 4 |
| **Admission control** | Waiting room with honest wait times; affected passengers first |
| **Pre-scaling** | When ops declares IROPS, orchestrator pools scale to IROPS size and the model gateway switches to the surge quota plan |
| **Multi-region / multi-platform** | Balanced-tier traffic spread across two or more regions or platforms with the same model family |
| **Defer non-urgent work** | Loyalty questions, post-trip feedback and marketing chats are queued or answered from cache |

## 4. Bottleneck: the passenger service system

PSS APIs are usually metered and slower than model calls. During IROPS:

- The optimizer reads inventory **once per flight** and shares results across PNRs, instead of each agent searching availability.
- Holds and reissues go through a **rate-limited queue** with priority by departure time.
- Read results (flight status, schedules) are cached for 30 to 60 s and invalidated by ops events.
- Bulkheads separate rebooking from check-in so one cannot starve the other.

## 5. Priority classes

| Priority | Traffic | Under overload |
|---|---|---|
| P0 | Affected passengers departing in the next 6 hours; special assistance | Admitted first, never shed |
| P1 | Other affected passengers; baggage delays | Admitted; may get options by notification instead of chat |
| P2 | General servicing, loyalty | Cache and small tier only; waiting room |
| Async | Post-event refunds processing, compensation claims | Queue |

## 6. Failover

| Failure | Behavior |
|---|---|
| Model provider region saturated | Spread to other regions/platforms; IROPS mode shortens loops; templates for accept-option flows |
| PSS slow | Queue writes, show "your new booking is being confirmed" with push notification on completion |
| Optimizer lagging | Agent falls back to live availability search for P0 passengers only |
| Notifications backlog | Prioritize earliest departures; SMS fallback |

## 7. SLOs

| SLI | Normal day | IROPS |
|---|---|---|
| Options visible after chat open | under 3 s | under 5 s |
| Turn completion p95 | under 8 s | under 10 s |
| Affected passengers notified with options | n/a | 90% within 20 min of cancellation |
| Reissue success | at least 99.5% | at least 99% |
| Entitlement statements matching engine | 100% | 100% |
