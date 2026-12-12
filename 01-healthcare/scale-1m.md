# Healthcare: Scaling to 1 Million Requests a Day

Builds on the shared [scaling chapter](../00-reference-architecture/04-scaling-to-1m-requests.md). Numbers come from `python3 tools/capacity_calculator.py healthcare`.

**See also:** [Visual guide](visual-guide.md) · [Starter code](../implementations/domains/healthcare/README.md)

![Scaling to 1M requests a day, animated](../assets/scale-1m.svg)

## 1. Traffic profile

- **Mix:** 60% patients (portal, app, phone), 30% clinician copilot, 10% back-office (prior authorization, referrals).
- **Peak:** Monday 8 to 10 am, when clinics open and patients call about weekend symptoms: **4x average**.
- **Long tasks:** prior-auth cases last days, but each agent step is short; they run as durable workflows, not open connections.

## 2. Capacity and cost

| Metric | Value |
|---|---|
| Requests per day | 1,000,000 |
| Average RPS | 11.6 |
| Peak factor | 4x |
| Peak RPS | 46 |
| p95 end-to-end latency budget | 15 s |
| Concurrent sessions at peak (Little's law) | 694 |
| Orchestrator pods at peak (50 sessions/pod, 1.5x headroom) | 21 |
| Blended LLM cost per request | $0.0464 |
| LLM cost per day (routed + cached) | $46,438 |
| LLM cost per day if everything ran on the balanced loop | $75,280 |

| Route | Share of traffic | LLM cost per request on this route |
|---|---|---|
| Semantic cache hit (FAQ, clinic hours, prep instructions) | 15% | $0.0000 |
| Simple navigation on small tier | 35% | $0.0017 |
| Clinical agent loop on balanced tier | 47% | $0.0750 |
| Complex prior-auth reasoning on frontier tier | 3% | $0.3440 |

| Model tier | LLM calls/s at peak | Input tokens/min at peak | Output tokens/min at peak |
|---|---|---|---|
| claude-haiku-5-5 | 141 | 37.4 M | 1.50 M |
| claude-sonnet-5-5 | 114 | 96.1 M | 4.12 M |
| claude-fable-5-2 | 1 | 3.3 M | 0.25 M |

Every request also pays for the router and the output guardrail on the small tier, including cache hits; that cost is in the blended figure.

**Reading the numbers:** the clinical loop is 47% of traffic but about 76% of cost, because chart context is large (14K tokens per call, 5 calls). The biggest saving is context engineering: compact FHIR projections and prompt caching of the system prompt, tool definitions and specialty templates.

## 3. Scaling design decisions

| Decision | Reason |
|---|---|
| Copilot summaries **pre-computed** the night before scheduled visits using the batch API | Moves about 20% of copilot load off the morning peak at lower cost; refreshed by CDC if new results arrive |
| Prior-auth evidence gathering runs as **async workflow steps** with a low-priority queue | Never competes with patient chat at peak |
| FHIR read replicas / EHR API caching for reference data (provider directory, locations) | EHR APIs are often the first non-LLM bottleneck |
| Separate **bulkheads** for patient, clinician and back-office pools | A prior-auth backlog cannot starve patient triage |
| Red-flag detector runs on dedicated, over-provisioned capacity with no shared rate limits | Safety path must never queue |

## 4. Priority classes

| Priority | Traffic | Under overload |
|---|---|---|
| P0 | Red-flag and triage | Never shed; dedicated capacity |
| P1 | Clinician copilot during visits, patient scheduling | Kept; may fall back to smaller tier for non-clinical parts |
| P2 | Prior-auth workflow steps, education content | Queued, resumes after peak |

## 5. Failover

| Failure | Behavior |
|---|---|
| Model provider region down | Fail over to the same model family in a second region inside the approved country and under BAA; if unavailable, patient chat shows phone and nurse-line options, copilot shows "AI summary unavailable" and the normal chart |
| EHR API down | Agent says it cannot access records right now; booking falls back to call-center callback request |
| Triage protocol engine down | All symptom conversations route to the nurse queue (fail closed) |

## 6. SLOs

| SLI | Target |
|---|---|
| Red-flag path response | under 1 s p99, 99.99% availability |
| Patient chat first token | under 1.5 s p95 |
| Copilot summary ready | under 10 s p95 (or pre-computed) |
| Prior-auth draft ready after order | under 4 h for 90% of cases |
| Unsafe triage downgrades | 0 in evals and audits |

## 7. Cost controls specific to healthcare

1. Pre-compute visit summaries in batch.
2. Keep specialty templates and policies in the cached prompt prefix.
3. Route administrative intents (billing questions, directions) to the small tier.
4. Use the frontier tier only for prior-auth criteria that the balanced tier marks as low confidence, with a monthly cap and alerting.
