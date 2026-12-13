# Lesson 4: Speed-ups that keep the answer the same (or nearly)

> **Goal:** choose between quantization, speculative decoding and prefix caching, and say what each one costs.

## The idea in one minute

Decode is memory-bound, so there are three ways to make it faster:

1. **Read fewer bytes per step:** quantization.
2. **Get more than one token per step:** speculative decoding.
3. **Skip work you have already done:** prefix caching.

## Quantization

Store weights (and optionally the KV cache) in fewer bits.

![Quantization](../assets/quantization.svg)

| Format | Bytes per weight | Llama 3.3 70B weights | Typical quality impact |
|---|---|---|---|
| bf16 | 2 | 141 GB | Baseline |
| fp8 | 1 | 71 GB | Usually very close to bf16 on Hopper and Blackwell GPUs |
| int4 (AWQ, GPTQ) | 0.5 | 35 GB | Noticeable on some tasks; always run your evals |

Fewer bytes per weight means fewer GPUs to hold the model and fewer bytes to read every decode step. On fp8 hardware the maths is faster too.

The catch is **outliers**. A few weights are much bigger than the rest. With one scale for a whole tensor, int4 rounds almost everything else to zero. Per-group scales (one scale per 32 or 128 weights) fix most of that. Lab 4 shows it on fake weights: one scale gives about 50% relative error; one scale per 32 weights gives about 8%.

## Speculative decoding

![Speculative decoding](../assets/speculative-decoding.svg)

A cheap **draft** (a small model, extra prediction heads such as EAGLE or MTP, or simply n-grams from the prompt) guesses the next *k* tokens. The big **target** model checks all *k* in one pass, keeps the guesses up to the first one it disagrees with, and adds one token of its own. The output is the same as the target alone would write.

If each guess is accepted with probability α:

```
expected tokens per target pass = (1 − α^(k+1)) / (1 − α)
speed-up ≈ expected tokens / (1 + k × draft cost)
```

| α (acceptance) | Best k | Speed-up (draft cost 5% of a target step) |
|---|---|---|
| 0.5 | 3 | 1.6× |
| 0.75 | 7 | 2.7× |
| 0.9 | 12 | 4.7× |

Speculative decoding shines at **small batch sizes**, where decode leaves the GPU's maths idle. At large batches the GPU is already busier, so gains shrink and can turn negative. Code, structured output and repetitive text have high acceptance; creative writing has low acceptance. vLLM supports EAGLE, MTP and n-gram drafts.

## Prefix caching

Many requests start with the same tokens: a system prompt, tool definitions, a long document, or an agent's history so far. **Prefix caching** keeps their KV blocks and reuses them, so prefill only runs on the new part.

| Where | What it is called | What you control |
|---|---|---|
| vLLM | Automatic prefix caching | On by default in recent releases; hit rate in metrics |
| SGLang | RadixAttention | A radix tree of cached prefixes, shared across requests |
| Claude API | Prompt caching | `cache_control` breakpoints; reads cost 0.025× to 0.1× of the input price, by model, writes 1.25× (5-minute) or 2× (1-hour); minimum 512-token prefix on current models |

Claude API prices checked December 13, 2026: see [sources](../sources.md).

The rule for all of them is the same: **stable content first, changing content last.** A timestamp at the top of a system prompt silently breaks the cache for everything after it.

```mermaid
flowchart LR
    subgraph Prompt[Prompt order]
        direction LR
        A[Tools + system prompt<br/>stable] --> B[Documents<br/>stable per session] --> C[Conversation so far<br/>grows] --> D[New user turn<br/>changes]
    end
    A -.cached.-> K[(KV / prompt cache)]
    B -.cached.-> K
    C -.cached up to last turn.-> K
```

In the simulator, 300 requests sharing a 3,000-token system prompt: TTFT p50 drops from 1.7 s to 0.04 s when prefix caching is on.

## Choosing

| If your problem is | Try first |
|---|---|
| The model does not fit, or decode is slow at small batch | fp8 weights |
| Single-user streaming speed (latency-critical, low traffic) | Speculative decoding |
| Long shared prompts, agents, RAG with repeated documents | Prefix caching |
| Too many users for the memory | fp8 KV cache, paged attention, more replicas |

## In the lab

[Lab 4](../labs/README.md#lab-4-speed-ups) measures all three. The exercise asks you to write `weights_gb()`, `expected_tokens()` and `speedup()`.

## Check yourself

1. Why can speculative decoding make a heavily loaded server slower?
2. Your agent's system prompt starts with "Current time: 10:42:07". What happens to caching?
3. Which speed-up changes the model's output, and how do you make sure it is acceptable?

<details><summary>Answers</summary>

1. At big batches decode is closer to compute-bound; verifying rejected guesses burns maths that real tokens needed.
2. The prefix changes every second, so nothing after it is ever reused. Move the time to the end or drop the seconds.
3. Quantization. Run your evaluation set at bf16 and at the quantized format and compare before you ship.

</details>
