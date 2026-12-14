# Lesson 7: Inference for agents at scale

> **Goal:** model what an agent loop does to an inference system, and turn that into replicas, dollars and design rules.

![Agent inference](../assets/agent-inference.svg)

## The idea in one minute

A chat turn is one model call. An agent task is a **loop** of calls: think, call a tool, read the result, think again. Every call sends the whole conversation so far. So an agent:

- reads far more input than it writes (often 20 to 50 input tokens per output token),
- re-reads almost the same prefix on every turn,
- waits on TTFT once per turn, so TTFT matters more than in chat,
- has a long tail: one slow call stalls the whole task.

The good news: almost all that input is a repeat. **Caching is the single biggest lever for agents**, on an API and on your own GPUs.

## One task, eight turns

Default task in `labs/infer/agent_load.py`: 6,000 tokens of system prompt and tool definitions, a 300-token user task, 8 turns, 250 output tokens per turn, 1,200 tokens per tool result.

| | Value |
|---|---|
| Input tokens over the task | 91,000 |
| Output tokens over the task | 2,000 |
| Input already seen on an earlier turn | 84% |
| Claude Sonnet 5.5, no caching | $0.20 per task |
| Claude Sonnet 5.5, prompt caching on every call | $0.064 per task |
| Self-hosted prefill time on turn 8, Llama 3.1 8B on one H100 | 678 ms without prefix caching, 59 ms with it |

Prices checked December 13, 2026. Run `python3 lab07_agent_capacity.py` and change the flags to model your own agent.

## Where the time goes in one agent task

```mermaid
sequenceDiagram
    participant A as Agent harness
    participant M as Model server
    participant T as Tool
    loop each turn
        A->>M: Whole history (mostly cached) + new tool result
        Note right of M: TTFT: prefill only the new tokens<br/>if the prefix is cached
        M-->>A: Streamed tool call (decode)
        A->>T: Run the tool
        T-->>A: Result (adds to the context)
    end
    A->>M: Final turn
    M-->>A: Answer
```

Task latency ≈ Σ over turns (TTFT + output tokens × TPOT + tool time). Shorten whichever term is biggest.

## Design rules for agent inference

1. **Keep the prefix byte-stable.** Tools, system prompt and earlier turns must not change between calls: no timestamps at the top, a fixed tool order, no reformatting of history. Append, never edit.
2. **Cache every call.** On the Claude API, put a cache breakpoint at the end of the conversation (or use automatic caching). On vLLM or SGLang, keep prefix caching on and route all calls of one task to the **same replica** (session affinity), or the cache on another replica is cold.
3. **Keep tool results short.** Every token a tool returns is read again on every later turn. Return the 20 lines that matter, not the 2,000-line log. The same is true of the model's own output: see [lesson 8](08-concise-output.md).
4. **Route by step.** Easy steps (classify, extract, check a guardrail) can go to a small model; hard reasoning goes to a big one. Each model has its own cache, so route by *task type*, not turn by turn within one task.
5. **Watch the context ceiling.** On self-hosted GPUs, KV memory per user grows every turn (lesson 2). Compact or summarise old turns before the context hurts capacity.
6. **Size on goodput.** Plan replicas from load tests with agent-shaped traffic (long, shared prefixes), at your SLO, with headroom for failover.

## Sizing a self-hosted fleet

```
model calls per second (peak) = tasks per day × calls per task ÷ 86,400 × peak-to-average ratio
replicas = ceil(output tokens per second at peak ÷ (replica output tokens per second inside the SLO × headroom))
```

Lab 7 runs the simulator with agent-shaped requests to find the replica's throughput inside the SLO, then sizes the fleet. With the defaults (100,000 tasks a day, peak 3× average), it suggests about 13 H100 replicas of Llama 3.1 8B before headroom. Long agent contexts cut a replica's goodput to a fraction of what short chat traffic gets.

To forecast demand from users and sessions, and to turn the cost into a price and a margin, see [lesson 9](09-token-economics.md). For the API side of the same question (requests a day, rate limits, cost per scenario), use the repository's [capacity calculator](../../tools/capacity_calculator.py) and [Scaling to 1 million requests a day](../../00-reference-architecture/04-scaling-to-1m-requests.md).

## The serving stack behind an agent platform

![Inside an inference server](../assets/serving-stack.svg)

```mermaid
flowchart LR
    H[Agent harness] --> GW[Gateway<br/>auth, rate limits]
    GW --> RT{Router}
    RT -->|easy steps| SM[Small model pool]
    RT -->|hard steps| LG[Large model pool]
    RT -->|bursty or regulated| API[Hosted API]
    SM --> OBS[(Metrics: TTFT, TPOT,<br/>cache hit rate, goodput)]
    LG --> OBS
    API --> OBS
```

## In the lab

[Lab 7](../labs/README.md#lab-7-agents-at-scale) prints the per-turn context, the API price with and without caching, and the fleet size. The exercise asks you to write `inputs_per_turn()`, `cacheable_share()` and `replicas_needed()`.

## Check yourself

1. Your agent's cost doubled after a teammate added the current date and time to the first line of the system prompt. Why?
2. Calls of one agent task are spread randomly across 10 vLLM replicas. What happens to prefix-cache hits, and what is the fix?
3. A tool returns 8,000 tokens and the agent runs 10 more turns after it. How many extra input tokens does that one result add?

<details><summary>Answers</summary>

1. The prefix now changes every call, so nothing is ever read from the cache; every turn pays full input price.
2. Most calls land on a replica that has never seen the prefix, so hits fall to about 1 in 10. Route each task (session) to one replica.
3. About 80,000 (8,000 × 10), before caching, plus its own first read.

</details>
