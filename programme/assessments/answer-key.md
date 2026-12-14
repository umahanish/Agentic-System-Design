# Answer key

> Keep this away from learners for real cohorts: copy the questions to your LMS or a private form and
> keep the key private. It is in the repository so co-trainers can review it.

## Pre-course diagnostic

1 b · 2 b · 3 b · 4 b · 5 b · 6 b · 7 b · 8 (no right answer; used for placement) · 9 b · 10 b · 11 b · 12 a

## Architecture assessment

| Q | Answer | Where it is taught |
|---|---|---|
| 1 | b | [Reference architecture, section 1](../../00-reference-architecture/README.md#1-what-is-an-agentic-system) |
| 2 | c | Same section |
| 3 | b | Same section |
| 4 | b | [Banking scenario](../../02-banking/README.md) |
| 5 | b | [Orchestrator LLD](../../00-reference-architecture/02-component-lld.md#6-agent-orchestrator) |
| 6 | b | [Semantic cache](../../00-reference-architecture/02-component-lld.md#4-semantic-cache) |
| 7 | b | [Data freshness with CDC](../../00-reference-architecture/02-component-lld.md#13-data-freshness-with-cdc) |
| 8 | b | [Prototype to production](../../00-reference-architecture/01-prototype-to-production.md) |
| 9 | a | [E-commerce scenario](../../04-ecommerce/README.md), [security chapter section 4](../../00-reference-architecture/03-security-and-guardrails.md#4-prompt-injection-defence-in-practice) |
| 10 | b | [HITL policy matrix](../../00-reference-architecture/03-security-and-guardrails.md#6-human-in-the-loop-policy-matrix) |
| 11 | b | [Scaling chapter](../../00-reference-architecture/04-scaling-to-1m-requests.md): 11.6 × 6 ≈ 69 |
| 12 | c | Same table: 69 × 8 ≈ 556 |
| 13 | b | Same chapter: peak factor and latency budget, not the daily total, decide fleet size |
| 14 | b | [Model gateway and fallback](../../00-reference-architecture/02-component-lld.md#14-model-gateway-and-fallback-provider) |
| 15 | b | [Output guardrails](../../00-reference-architecture/02-component-lld.md#15-output-guardrails) |
| 16 | Gate 1 "Is it useful?", Gate 2 "Is it safe?", Gate 3 "Can it scale?" | Prototype to production |
| 17 | Any two: wrong output can harm a patient; regulation and liability sit with licensed clinicians; protected health information must be handled under strict rules; deterministic rules are auditable and testable | [Healthcare scenario](../../01-healthcare/README.md) |
| 18 | Any four in order: input guardrails, semantic cache, router, orchestrator, tools (tool gateway), output guardrails | [Request lifecycle](../../00-reference-architecture/README.md) |
| 19 | Any three: provider rate limits and quotas, cache and data-store capacity, tool and downstream API capacity, multi-region failover, cost controls and routing mix, observability volume, on-call and approval staffing | [Production readiness, section 9](../../00-reference-architecture/05-production-readiness.md) |
| 20 | An eval set with attack cases and normal cases; measure block rate on attacks and false-positive rate on normal requests before and after; run it as a release gate | [Security chapter section 8](../../00-reference-architecture/03-security-and-guardrails.md#8-red-teaming-and-continuous-testing) |
