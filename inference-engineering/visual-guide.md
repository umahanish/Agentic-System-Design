# Visual guide

Every picture in the module, for slides and whiteboards. The SVGs animate on GitHub and in any browser; drop them straight into a slide as images. The pictures that show numbers are computed from the lab code by [`tools/gen_visuals.py`](tools/gen_visuals.py).

## Animated pictures

### Prefill, then decode

![Prefill, then decode](assets/token-generation.svg)

The prompt is read in one parallel pass (compute-bound); the answer is written one token per pass (memory-bound). Lesson [1](lessons/01-how-a-token-is-made.md).

### The roofline

![The roofline](assets/roofline.svg)

Decode sits left of the ridge point even at large batches, so bandwidth sets its speed. *Computed.* Lesson [1](lessons/01-how-a-token-is-made.md).

### The KV cache

![The KV cache](assets/kv-cache.svg)

Without a cache, every step recomputes the past; with one, only the new token is computed. Lesson [2](lessons/02-kv-cache-and-memory.md).

### Paged attention

![Paged attention](assets/paged-attention.svg)

Reserving the maximum wastes memory; blocks on demand fit more users. Lesson [2](lessons/02-kv-cache-and-memory.md).

### Static versus continuous batching

![Static versus continuous batching](assets/batching.svg)

Static batches leave slots idle; continuous batching refills them at the next step. Lesson [3](lessons/03-batching-and-scheduling.md).

### Quantization

![Quantization](assets/quantization.svg)

Fewer bits per weight: fewer GPUs and fewer bytes per decode step. *Computed.* Lesson [4](lessons/04-speed-ups.md).

### Speculative decoding

![Speculative decoding](assets/speculative-decoding.svg)

Guess cheaply, verify in one pass, keep the agreed run. Lesson [4](lessons/04-speed-ups.md).

### Latency metrics

![Latency metrics](assets/latency-metrics.svg)

TTFT, ITL, TPOT and E2E are different parts of the wait. Lesson [5](lessons/05-metrics-and-slos.md).

### Load curve

![Load curve](assets/load-curve.svg)

Throughput flattens while p99 TTFT explodes: plan on goodput. *Computed.* Lesson [5](lessons/05-metrics-and-slos.md).

### Cost levers

![Cost levers](assets/cost-levers.svg)

Caching, batching and routing stack. *Computed from Claude API list prices, December 13, 2026.* Lesson [6](lessons/06-serving-choices-and-cost.md).

### Agent inference

![Agent inference](assets/agent-inference.svg)

An agent re-reads its history every turn; most input is a repeat. *Computed.* Lesson [7](lessons/07-inference-for-agents.md).

### Concise output

![Concise output](assets/concise-output.svg)

Three answers to one question: verbose, STE and too short. Output tokens, time to write, output cost and facts kept. *Computed from lab 8's samples and Claude API list prices, December 14, 2026.* Lesson [8](lessons/08-concise-output.md).

### Token economics

![Token economics](assets/token-economics.svg)

The four pillars as one loop: utility, demand, supply and monetization, and one agent task's cost, price and value on a log scale. *Computed from lab 9's example inputs and Claude API list prices, December 14, 2026.* Lesson [9](lessons/09-token-economics.md).

### A clinical STE rewriter agent

![A clinical STE rewriter agent](assets/clinical-ste-agent.svg)

Lab 10's graph: a small model for triage, a larger model with a cached prompt for the rewrite, a zero-token Python linter that sends errors back, and human review. The bars show the monthly cost of five designs for 10,000 documents. *Computed from lab 10's offline run and Claude API list prices, December 14, 2026.* Lab [10](labs/lab10/README.md).

### Lab 10 in six steps

![Lab 10 in six steps: four nodes with TTFT and TPOT, the circuit breaker, and the cost of each node](assets/clinical-ste-six-steps.svg)

The same agent with the audit node, as the lab's six steps teach it: triage, rewriter, linter and audit, each with its TTFT and TPOT, the retry loop with its circuit breaker after 2 retries, and how the bill splits by node (the audit is about three quarters of it). *Computed from lab 10's offline run and Claude API list prices, December 14, 2026; times are simulated.* Lab [10](labs/lab10/README.md).

### Inside an inference server

![Inside an inference server](assets/serving-stack.svg)

What happens inside vLLM, SGLang or a hosted API, step by step. Lesson [7](lessons/07-inference-for-agents.md).

## Diagrams for the whiteboard

### The two phases

```mermaid
flowchart LR
    P[Prompt tokens] --> PF[Prefill: one parallel pass<br/>compute-bound]
    PF --> T1([First token = TTFT])
    T1 --> D[Decode step: read all weights<br/>+ KV cache, emit 1 token]
    D -->|not finished| D
    D --> E([Last token = E2E])
```

### Where GPU memory goes

```mermaid
pie showData
    title Llama 3.1 8B on one H100 (GB, 90% usable)
    "Weights (bf16)" : 16.1
    "Reserve (activations, graphs)" : 4
    "KV cache pool" : 51.9
    "Held back (10%)" : 8
```

### One scheduler step

```mermaid
flowchart TD
    S([Start of step]) --> F[Remove finished sequences]
    F --> A{Free KV above watermark?}
    A -- yes --> J[Admit waiting requests]
    A -- no --> C
    J --> C[Build step: decode tokens + a prefill chunk]
    C --> G[One forward pass]
    G --> S
```

### Which speed-up first

```mermaid
flowchart TD
    Q{What is the problem?} --> A[Model does not fit,<br/>or decode slow at small batch]
    Q --> B[One user's stream<br/>too slow, low traffic]
    Q --> C[Long shared prompts,<br/>agents, repeated documents]
    Q --> D[Too few users per GPU]
    A --> A1[fp8 weights]
    B --> B1[Speculative decoding]
    C --> C1[Prefix / prompt caching]
    D --> D1[fp8 KV cache, shorter context,<br/>more replicas]
```

### Agent call routing

```mermaid
flowchart LR
    H[Agent harness] --> GW[Gateway]
    GW --> RT{Router}
    RT -->|easy steps| SM[Small model]
    RT -->|hard steps| LG[Large model]
    RT -->|offline jobs| BT[Batch API]
    SM --> OBS[(TTFT, TPOT, cache hits, goodput)]
    LG --> OBS
    BT --> OBS
```

### Where a shorter answer saves

```mermaid
flowchart LR
    R[Style rule in the<br/>cached system prompt] --> O[Fewer output tokens]
    O --> D[Less decode time]
    O --> C[Lower output cost]
    O --> K[KV slot free sooner:<br/>more req/s in the SLO]
    O --> A[Less re-read input<br/>on later agent turns]
```

### Token economics as a loop

```mermaid
flowchart LR
    U[Users] -- "4 Monetization:<br/>revenue and margin" --> P[Your AI product]
    P -- "1 Utility:<br/>value per task" --> U
    P -- "2 Demand:<br/>tokens a day, peak rate" --> S[Token supply]
    S -- "3 Supply:<br/>availability and cost" --> P
```

## Regenerate the pictures

```bash
python3 inference-engineering/tools/gen_visuals.py
```
