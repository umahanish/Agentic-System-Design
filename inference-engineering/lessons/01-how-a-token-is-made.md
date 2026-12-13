# Lesson 1: How a token is made

> **Goal:** explain why the first token and the rest of the answer have different speeds, and which hardware limit sets each one.

![Prefill, then decode](../assets/token-generation.svg)

## The idea in one minute

A language model answers in two phases.

1. **Prefill** reads the whole prompt in one pass. Every prompt token goes through the model at the same time, so the GPU does a huge matrix multiply. It is limited by **maths** (FLOPs). Prefill ends with the first output token, so it sets **time to first token (TTFT)**.
2. **Decode** writes the answer one token at a time. Each step runs the model for just one new token per sequence, but it still has to read **every weight** and the **whole KV cache** from GPU memory. It is limited by **memory bandwidth**. It sets **time per output token (TPOT)**.

Most of the time in a long answer is decode. Most of the engineering in this module is about making decode cheaper.

## Why the two phases hit different limits

Every GPU has two speeds: how fast it does maths and how fast it reads memory. Their ratio is the **ridge point**.

| GPU (dense, bf16) | Memory | Bandwidth | Peak maths | Ridge point |
|---|---|---|---|---|
| NVIDIA H100 SXM | 80 GB | 3.35 TB/s | 989 TFLOPS | about 295 FLOPs per byte |
| NVIDIA H200 | 141 GB | 4.8 TB/s | 989 TFLOPS | about 206 |
| NVIDIA B200 | 180 GB | 8 TB/s | 2,250 TFLOPS | about 281 |
| AMD MI300X | 192 GB | 5.3 TB/s | 1,307 TFLOPS | about 247 |

Specs checked December 13, 2026 (see [sources](../sources.md)). Vendor pages often quote sparse figures, which are twice these.

**Arithmetic intensity** is the FLOPs a job does per byte it reads. A model does about 2 FLOPs per parameter per token.

- Prefill of 2,000 tokens reuses each weight 2,000 times: intensity in the thousands, far above the ridge. Compute-bound.
- Decode of one token uses each weight once: intensity about 1. Far below the ridge. Memory-bound.

![Roofline](../assets/roofline.svg)

So the floor for one decode step is simply *bytes of weights ÷ memory bandwidth*. Llama 3.1 8B in bf16 is 16 GB; on an H100 that is 16 ÷ 3,350 GB/s ≈ **4.8 ms per token**, about 200 tokens per second at best, no matter how many FLOPs the GPU has.

## Batching is the free lunch

If one decode step must read all the weights anyway, it can make a token for 64 users with almost the same reads as for one. The extra cost is only each user's own KV cache. That is why the total throughput of a server climbs steeply with batch size while each user slows down only a little.

```mermaid
flowchart LR
    P[Prompt tokens] --> PF[Prefill: one parallel pass<br/>compute-bound]
    PF --> T1([First token = TTFT])
    T1 --> D[Decode step: read all weights<br/>+ KV cache, emit 1 token]
    D -->|not finished| D
    D --> E([Last token = E2E])
```

## Numbers to remember

| Quantity | Rule of thumb |
|---|---|
| FLOPs per token | 2 × parameters (plus attention, which grows with context) |
| Weights in memory | parameters × bytes per weight (bf16 = 2, fp8 = 1, int4 = 0.5) |
| Fastest decode step | weight bytes ÷ memory bandwidth |
| TTFT | queue wait + prefill time |
| E2E | TTFT + (output tokens − 1) × TPOT |

## In the lab

[Lab 1](../labs/README.md#lab-1-prefill-vs-decode) computes TTFT and TPOT for one request, shows that prefill is compute-bound and decode is memory-bound, and sweeps the batch size. The exercise asks you to write `intensity()`, `bound()` and `decode_floor_ms()`.

## Key terms

**Prefill**, **decode**, **TTFT**, **TPOT**, **arithmetic intensity**, **ridge point**, **memory-bound**, **compute-bound**. Definitions: [glossary](../glossary.md).

## Check yourself

1. A user complains the answer *starts* slowly but then streams fast. Which phase do you look at first?
2. Why does buying a GPU with twice the FLOPs but the same bandwidth barely help single-user decode?
3. Llama 3.3 70B in fp8 is about 70 GB. Roughly how fast can one H200 decode one sequence?

<details><summary>Answers</summary>

1. Prefill and the queue in front of it: TTFT = queue wait + prefill. Long prompts and busy servers are the usual causes.
2. Decode is memory-bound. It waits on reading weights, not on maths, so extra FLOPs sit idle.
3. 70 GB ÷ 4,800 GB/s ≈ 15 ms per token at best, so about 65 tokens per second before any other overhead.

</details>
