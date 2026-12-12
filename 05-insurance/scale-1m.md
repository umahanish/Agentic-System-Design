# Insurance: Scaling to 1 Million Requests a Day

Builds on the shared [scaling chapter](../00-reference-architecture/04-scaling-to-1m-requests.md). Numbers come from `python3 tools/capacity_calculator.py insurance`.

**See also:** [Visual guide](visual-guide.md) · [Starter code](../implementations/domains/insurance/README.md)

![Scaling to 1M requests a day, animated](../assets/scale-1m.svg)

## 1. Traffic profile

- **Mix:** 50% FNOL and claim status, 35% adjuster copilot, 15% underwriting assistant.
- **Peak:** catastrophe event (hurricane, hail, wildfire): **15x average** for 24 to 72 hours, concentrated in one region.
- **Heavy context:** policy forms, endorsements and claim files make insurance the most token-heavy scenario.

## 2. Capacity and cost

| Metric | Value |
|---|---|
| Requests per day | 1,000,000 |
| Average RPS | 11.6 |
| Peak factor | 15x |
| Peak RPS | 174 |
| p95 end-to-end latency budget | 20 s |
| Concurrent sessions at peak (Little's law) | 3,472 |
| Orchestrator pods at peak (50 sessions/pod, 1.5x headroom) | 105 |
| Blended LLM cost per request | $0.0647 |
| LLM cost per day (routed + cached) | $64,676 |
| LLM cost per day if everything ran on the balanced loop | $90,780 |

| Route | Share of traffic | LLM cost per request on this route |
|---|---|---|
| Semantic cache hit (how to file, documents needed) | 15% | $0.0000 |
| Claim status on small tier | 35% | $0.0010 |
| FNOL intake and coverage loop on balanced tier | 46% | $0.0905 |
| Complex coverage / fraud review on frontier tier | 4% | $0.5604 |

| Model tier | LLM calls/s at peak | Input tokens/min at peak | Output tokens/min at peak |
|---|---|---|---|
| claude-haiku-5-5 | 469 | 100.0 M | 3.44 M |
| claude-sonnet-5-5 | 427 | 410.0 M | 17.94 M |
| claude-fable-5-2 | 7 | 33.3 M | 1.67 M |

**Reading the numbers:** insurance has the highest cost per request and the most concurrent sessions, because of long contexts and a 20 s latency budget. The 410M input tokens per minute at CAT peak on the balanced tier is not realistic to serve interactively from a single provider region, so CAT mode must cut tokens per request and move work to asynchronous processing.

## 3. CAT-mode scaling playbook

| Lever | Effect |
|---|---|
| **Proactive outreach** to policyholders in the declared CAT area with a simplified FNOL link | Spreads intake over time; pre-fills policy and address |
| **Streamlined CAT FNOL checklist** | Fewer slots (safety, address, cause, photos, habitability); detailed questions later by the adjuster team; fewer agent steps |
| **Asynchronous documents and vision** | Photo analysis on queues; the conversation does not wait |
| **Adjuster copilot summaries precomputed in batch** overnight for new CAT claims | Moves copilot load off the daytime peak at batch pricing |
| **Coverage analysis on demand only** | Not run for every claim at intake; adjuster triggers it |
| **Admission control** | Policyholders in the CAT area and with uninhabitable homes first |
| **Regional spread** | Balanced-tier traffic across multiple regions and platforms with the same model family |
| **Staffing surge** | Independent adjusters onboarded to the copilot with role-limited access |

## 4. Priority classes

| Priority | Traffic | Under overload |
|---|---|---|
| P0 | Safety, uninhabitable homes, injuries | Admitted first; human escalation lane |
| P1 | CAT FNOL, claim status for CAT claims | Admitted; documents processed asynchronously |
| P2 | Non-CAT servicing, underwriting assistant | Queued; underwriting batch processing paused |
| Batch | Copilot pre-summaries, submission ingestion | Nightly or off-peak |

## 5. Failover

| Failure | Behavior |
|---|---|
| Model provider saturated | Template-driven FNOL form (no model) with the same checklist; conversation resumes later |
| Policy admin system slow | Accept FNOL with policy lookup deferred; verify before claim creation |
| Document pipeline backlog | Accept uploads, show processing status, notify when done |
| Region loss | Active-active; FNOL sessions persisted, resumable |

## 6. SLOs

| SLI | Target |
|---|---|
| FNOL first token | under 1.5 s p95 |
| FNOL created (excluding document processing) | under 10 minutes median conversation time |
| Photo processing | under 15 min p95 normal, under 2 h in CAT |
| Copilot claim summary | under 20 s on demand, or precomputed |
| Coverage statements to policyholders by AI | 0 |
