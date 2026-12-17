# Bank 5: Inference, cost and scale

Scenarios about serving agents to many users: capacity maths, latency, cost, provider limits and
self-hosting. Interviewers want numbers. Show the formula, state your assumptions, then round.

### SC-01: One million requests a day
**Role:** Architect · **Level:** Core (4 to 6 years) · **Time:** 15 minutes

> **Scenario:** A bank's assistant must handle 1 million requests a day. Peak traffic is 6 times the
> average (paydays and month-end). Each request takes 8 seconds end to end at p95, and one orchestrator
> pod handles about 50 concurrent sessions. Estimate the fleet and explain what really limits you.

**What the interviewer is testing:** back-of-the-envelope capacity planning with Little's law, and
knowing that token limits often bind before compute.

**Model answer**

1. **Average rate.** 1,000,000 / 86,400 ≈ **11.6 requests per second**. That sounds small.
2. **Peak.** 11.6 x 6 ≈ **69 requests per second**.
3. **Concurrency (Little's law).** Requests in flight = arrival rate x time in system = 69 x 8 ≈ **556
   concurrent sessions**.
4. **Pods.** 556 / 50 ≈ 11.1; with 50% headroom for failures and spikes, about **17 pods**, spread over
   at least three zones.
5. **What really limits you: tokens.** If each request makes 3 model calls of about 6,000 input tokens,
   peak input is 69 x 3 x 6,000 x 60 ≈ **75 million input tokens per minute**. That is likely above a
   default provider quota. Levers: prompt caching for the stable prefix, a semantic cache for repeated
   questions, routing simple intents to a small model, and negotiated or provisioned throughput.
6. **Say what you would verify:** real peak factor from traffic history, real latency distribution,
   and a load test to find the knee of the latency curve.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Uses peak rate and Little's law for concurrency | Sizes for the daily average |
| States assumptions and rounds sensibly | Produces precise numbers with no assumptions |
| Notices tokens per minute as the binding limit | Only counts pods and CPUs |
| Plans a load test to confirm | Trusts the estimate as final |

**Follow-ups**

- Latency doubles during an incident. What happens to concurrency and pods?
- How would you size the semantic cache and estimate its hit rate?
- Why might you still need 100 pods for an assistant with long agent tasks?

**Go deeper:** [The capacity formulas](../../00-reference-architecture/04-scaling-to-1m-requests.md#1-the-capacity-formulas) ·
[Little's law and sizing](../../problem-to-production/deep-dives/slos-and-load-testing.md#3-littles-law-and-sizing) ·
run `python3 tools/capacity_calculator.py`

### SC-02: The bill tripled in a month
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A client's model API bill went from $40,000 to $120,000 a month. Traffic grew only 20%.
> The CFO wants a plan this week. Where do you look and what do you change?

**What the interviewer is testing:** cost attribution and the cost levers in the right order.

**Model answer**

1. **Attribute before optimising.** Break cost down by feature, model tier, input versus output tokens,
   cached versus uncached input, and cost per resolved task. Usually one change explains most of it: a
   new feature with long context, a prompt that grew, agents looping, or traffic moved to a bigger model.
2. **Levers, cheapest first:**
   - **Prompt caching.** Put the stable part (system prompt, tool definitions, documents) first and
     unchanged; cache reads are priced at a small fraction of normal input.
   - **Shorter outputs.** Output tokens cost several times input tokens. Ask for concise output and set
     sensible limits.
   - **Model routing.** Simple intents to a small model; the large model only for hard cases.
   - **Trim context.** Retrieve fewer, better chunks; compact long histories.
   - **Batch processing** for work that can wait (for example the Batch API at half price for offline
     jobs).
   - **Fix loops** with step budgets.
3. **Put guards in place.** Per-feature budgets, cost alerts, and cost per task as a release metric, so
   a prompt change that doubles cost fails review.
4. **Report** savings per lever against the baseline, and quality checks proving nothing broke.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Attributes cost by feature, model and token type first | Switches everything to the cheapest model |
| Applies caching, output length and routing in order | Cuts the context and hopes quality holds |
| Adds budgets and cost per task to the release gate | One-off clean-up |
| Shows quality did not drop | Reports savings only |

**Follow-ups**

- Why does output length matter more than input length for cost?
- What breaks prompt caching without anyone noticing?
- How would you charge internal teams for their usage?

**Go deeper:** [The levers, cheapest first](../../problem-to-production/deep-dives/tokenomics-and-inference.md#2-the-levers-cheapest-first) ·
[Serving choices and cost](../../inference-engineering/lessons/06-serving-choices-and-cost.md)

### SC-03: Self-host or API?
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** The infrastructure team says "API costs are too high; let's buy GPUs and host an
> open-weight model". The AI team says "the API model is better". Leadership asks you to recommend.

**What the interviewer is testing:** a fair total-cost comparison, and the non-cost factors.

**Model answer**

1. **Compare cost per useful task, not per token.** For self-hosting: GPU cost (owned or rented) per
   hour, divided by tokens actually served per hour at your **real utilisation**. Idle GPUs at night
   still cost money; APIs charge only for use. Add people: an on-call platform team, upgrades, security
   patches, evals for each model update.
2. **Compare quality on your evals.** If the open model needs two attempts or more human review, its
   cheaper tokens may cost more per resolved task.
3. **Non-cost factors.** Data residency and sovereignty, control over model versions, latency inside
   your network, the ability to fine-tune, and supply (GPU availability) can favour self-hosting.
   Fastest access to the best models and no capacity planning favour the API.
4. **Often the answer is both.** Route high-volume, simpler or sensitive tasks to a self-hosted model,
   and hard reasoning to the API, behind one model gateway so you can move traffic.
5. **Decide with a pilot:** run one workload on both for two weeks with the same evals and real traffic,
   and compare full cost and quality.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Uses real utilisation and people cost in the comparison | Compares GPU hourly price with API token price only |
| Compares cost per resolved task with quality included | Assumes open and API models are equally good |
| Names residency, control and supply as real factors | Decides on cost alone |
| Proposes a hybrid behind a gateway and a pilot | All or nothing |

**Follow-ups**

- What utilisation do you need before self-hosting is cheaper? How would you calculate it?
- How do you serve a model when you cannot get GPUs for three months?
- Who patches the serving engine when a security fix comes out?

**Go deeper:** [Self-hosted cost](../../inference-engineering/lessons/06-serving-choices-and-cost.md#self-hosted-cost) ·
[Model supply](../../problem-to-production/deep-dives/model-supply.md#5-enterprise-models)

### SC-04: The voice agent is too slow
**Role:** Architect, FDE · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** A voice assistant for a call centre must start speaking within about one second.
> Today the time to first token is 2.5 seconds at p95, and long answers make callers interrupt. Make it
> fast enough.

**What the interviewer is testing:** latency anatomy (prefill and decode) and the right levers for
each.

**Model answer**

1. **Measure the pieces.** Speech-to-text, network, queue time, **prefill** (reading the prompt,
   depends on input length), **decode** (writing, depends on output length), tool calls, and
   text-to-speech. Fix the biggest piece first.
2. **Cut prefill.** Shorter prompts; prompt caching of the stable prefix so it is not processed again;
   retrieve fewer chunks; keep tool definitions minimal.
3. **Cut perceived latency.** Stream tokens and start speech synthesis on the first sentence. Say a
   short acknowledgement immediately while a tool runs.
4. **Use the right model per step.** A small fast model for intent and simple answers; a larger model
   only when needed, ideally in the background.
5. **Shorten answers.** Spoken answers should be one or two sentences; output length drives decode time.
6. **If self-hosting,** speculative decoding, quantisation and keeping the server below the knee of its
   latency curve help; overloaded servers spend most time in the queue.
7. **SLO:** time to first audio at p95, measured end to end, not just model latency.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Breaks latency into stages and finds the biggest | "Use a faster model" |
| Knows prefill depends on input and decode on output | Treats latency as one number |
| Uses streaming and early acknowledgements | Waits for the full answer |
| Sets an end-to-end SLO on time to first audio | Measures only the model call |

**Follow-ups**

- How does a tool call in the middle of an answer affect latency, and how do you hide it?
- What does queueing do to p99 when the server is near capacity?
- How would you test latency under real call-centre load?

**Go deeper:** [How a token is made](../../inference-engineering/lessons/01-how-a-token-is-made.md) ·
[Where the time goes in one agent task](../../inference-engineering/lessons/07-inference-for-agents.md#where-the-time-goes-in-one-agent-task)

### SC-05: Rate limited at the worst moment
**Role:** Architect · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** During a sales peak, your model provider returns HTTP 429 (rate limited) for 20% of
> calls, and for 15 minutes the provider has a partial outage. Users see errors. Design for next time.

**What the interviewer is testing:** admission control, priorities and fallback.

**Model answer**

1. **Know your limits.** Provider limits are usually per minute on requests, input tokens and output
   tokens. Track headroom on each as a metric, and alert at 70% of a limit.
2. **Control admission yourself.** A token bucket per user and per tenant at the gateway, and a global
   budget that stays under the provider limit. Excess requests queue (with a timeout) or get a polite
   "busy" answer rather than an error.
3. **Prioritise.** Paying customers and transactions in progress first; background jobs and analytics
   pause. Retries use exponential backoff with jitter and respect `retry-after`.
4. **Fall back.** A model gateway can fail over to another region or deployment of the same model
   family (for example the same model on a cloud platform) so prompts and behaviour stay similar, then to
   a smaller model with reduced features.
5. **Degrade gracefully.** Serve cached answers for common questions, switch off expensive features,
   and show clear status to users.
6. **Prevent.** Capacity planning with peak factors, provisioned throughput for known peaks, and load
   tests with the 429 behaviour simulated.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Treats provider limits as a capacity to manage | Retries immediately in a loop |
| Has admission control and priorities | First come, first served |
| Fails over to the same model family first | Falls back to any model with untested prompts |
| Degrades features instead of failing | Shows raw errors to users |

**Follow-ups**

- Retries made the outage worse. Why, and how do you stop it?
- How do you test failover without a real outage?
- What do you put on the status page?

**Go deeper:** [Rate limiting and admission control](../../00-reference-architecture/04-scaling-to-1m-requests.md#5-rate-limiting-and-admission-control) ·
[Model gateway and fallback provider](../../00-reference-architecture/02-component-lld.md#14-model-gateway-and-fallback-provider)

### SC-06: Out of memory at long context
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** You serve an open-weight model with vLLM on GPUs. With short prompts it handles 60
> concurrent users. When a new feature sends 60,000-token documents, the server handles only a few users
> at once and latency explodes. Explain and fix.

**What the interviewer is testing:** the KV cache as the capacity limit for self-hosted serving.

**Model answer**

1. **Explain.** Every token in every active request keeps keys and values in GPU memory: the **KV
   cache**. Its size per token is about 2 (keys and values) x layers x KV heads x head size x bytes per
   value. Long contexts use far more KV memory per request, so fewer requests fit, batches shrink and
   requests queue.
2. **Quantify** with the model's config: compute KV bytes per token, multiply by context length, and
   compare with GPU memory left after the weights. That gives the maximum concurrent long requests.
3. **Fixes on the serving side:** a quantised KV cache (for example fp8), prefix caching when many
   requests share the same document, chunked prefill so long prompts do not block short ones, and more
   or larger GPUs (tensor parallelism) for the long-context pool.
4. **Fixes on the product side:** retrieve the relevant parts instead of sending the whole document;
   summarise once and reuse; send long-document jobs to a separate pool or a batch queue.
5. **Separate pools** for short interactive traffic and long-context work, each sized and autoscaled on
   its own metrics (queue length, KV cache usage).

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Identifies KV cache memory as the limit | Blames the GPU being slow |
| Estimates KV size from the model's shape | Guesses capacity |
| Combines serving fixes with product fixes | Only buys more GPUs |
| Splits traffic into pools by context length | Mixes long and short requests in one pool |

**Follow-ups**

- Why does grouped-query attention reduce KV cache size?
- Which vLLM metrics would you alert on?
- When is a hosted API with long context simply the better answer?

**Go deeper:** [The KV cache and GPU memory](../../inference-engineering/lessons/02-kv-cache-and-memory.md) ·
[KV cache memory](../../problem-to-production/deep-dives/tokenomics-and-inference.md#5-kv-cache-memory-why-context-length-is-a-capacity-decision)

### SC-07: What should we charge?
**Role:** Architect, FDE · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** Your company sells an AI support agent to other businesses at $30 per support seat per
> month. A large customer's usage is so heavy that model costs exceed what they pay. Sales wants to
> keep the price. Product asks you to explain the unit economics and propose options.

**What the interviewer is testing:** tokenomics: connecting tokens to value, cost and pricing.

**Model answer**

1. **Find the unit of value.** For support, it is a resolved ticket. Measure cost per resolved ticket
   (model tokens, tool calls, retrieval, infrastructure, human hand-offs) and value per resolved ticket
   for the customer (agent time saved).
2. **See why seats break.** Seat pricing assumes usage per seat is roughly stable. Agents make cost
   scale with work done, not with seats, so heavy users are subsidised by light ones.
3. **Lower cost first** for this customer: caching, routing, concise output, fixing loops (see SC-02).
   Often this alone moves cost down a lot.
4. **Pricing options:** seats with a fair-use allowance of resolutions and a per-resolution charge
   above it; pure usage pricing per resolution; or outcome-based pricing. Each shifts risk differently
   between you and the customer.
5. **Protect margin** with per-tenant budgets and alerts, and a dashboard of gross margin per customer.
6. **Recommend** one option with numbers, and the customer conversation to go with it.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Measures cost and value per resolved task | Talks only about price per token |
| Explains why seat pricing breaks for agents | "Raise the price" |
| Reduces cost before changing price | Changes price without fixing waste |
| Offers options with their risk trade-offs | One option, no numbers |

**Follow-ups**

- How would you forecast cost for a new customer before signing?
- A competitor prices per resolution at half your cost. What do you check first?
- Which metric would you show the customer every month?

**Go deeper:** [Token economics](../../inference-engineering/lessons/09-token-economics.md)

### SC-08: Twenty times normal traffic in one hour
**Role:** Architect · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** An airline's rebooking assistant normally serves 50 requests per second. When a storm
> closes a hub, traffic jumps to 20 times normal within an hour, and 40,000 passengers need new flights.
> Design for the surge.

**What the interviewer is testing:** surge design: queues, pre-computation and graceful degradation,
instead of sizing everything for the peak.

**Model answer**

1. **Separate the work.** Most passengers need the same thing: a new flight. Pre-compute rebooking
   options in a batch job as soon as the disruption is known, using the airline's rules engine, so the
   assistant mostly *presents and confirms* options instead of reasoning from scratch.
2. **Queue and inform.** Put requests in a queue with honest waiting times. Notify passengers
   proactively (message with their proposed new flight and a confirm link), which removes many chats.
3. **Scale what scales.** Autoscale the stateless orchestrator on queue length. Reserve model capacity
   in advance for known risk seasons; keep a fallback deployment.
4. **Protect the systems of record.** The reservation system is the real bottleneck; rate-limit tool
   calls to it and make bookings idempotent.
5. **Degrade on purpose.** Switch off non-essential features (upsell, loyalty questions) during the
   surge. Route complex cases (families, special assistance) to people with full context.
6. **Practise.** Game-day tests with recorded disruption traffic.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Pre-computes options and contacts passengers proactively | Lets 40,000 users each start an open-ended agent chat |
| Queues with honest waiting times | Times out under load |
| Protects the reservation system with limits and idempotency | Scales the agent and overloads the backend |
| Switches off non-essential features in a surge | Keeps everything on |

**Follow-ups**

- How do you decide which passengers get rebooked first?
- What legal rules on passenger rights would the assistant have to respect?
- How would you test this without a real storm?

**Go deeper:** [Airline scenario](../../03-airline/README.md) ·
[Airline scale for 1M](../../03-airline/scale-1m.md)
