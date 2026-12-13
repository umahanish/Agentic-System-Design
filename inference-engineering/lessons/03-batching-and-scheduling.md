# Lesson 3: Batching and scheduling

> **Goal:** explain continuous batching, chunked prefill and preemption, and read a scheduler's trade-off between latency and throughput.

![Static versus continuous batching](../assets/batching.svg)

## The idea in one minute

Lesson 1 showed that one decode step costs about the same for 1 or 64 sequences. So a server wants as many sequences in each step as memory allows. *How* it fills the batch decides what users feel.

- **Static batching** takes N requests, runs them until the longest one finishes, then takes the next N. Slots that finish early sit idle, and new requests wait for the whole batch.
- **Continuous batching** (also called iteration-level or in-flight batching) decides the batch again at **every step**. A finished sequence leaves, and a waiting one joins at the next step.

Every modern engine (vLLM, SGLang, TensorRT-LLM, and the hosted APIs) uses continuous batching.

## What the simulator shows

Llama 3.1 8B on one H100, 300 requests arriving at 6 per second (prompts about 1,500 tokens, answers about 250), from `python3 lab03_batching.py`:

| Scheduler | TTFT p50 | TTFT p99 | Output tokens/s |
|---|---|---|---|
| Static batches | 22.7 s | 41.9 s | 1,081 |
| Continuous | 0.066 s | 0.33 s | 1,721 |
| Continuous + chunked prefill | 0.069 s | 0.27 s | 1,738 |

These are model outputs, not benchmarks, but the shape matches what you will see on a real server.

## One step of a continuous-batching scheduler

```mermaid
flowchart TD
    S([Start of step]) --> F[Remove finished sequences,<br/>free their KV blocks]
    F --> A{Free KV blocks<br/>above the watermark?}
    A -- yes --> J[Admit waiting requests<br/>into the batch]
    A -- no --> P{Running sequences<br/>need new blocks?}
    J --> P
    P -- no room --> X[Preempt the newest sequence:<br/>free its blocks, recompute later]
    P -- ok --> C[Build the step: decode tokens<br/>+ a chunk of prefill]
    X --> C
    C --> G[One forward pass on the GPU]
    G --> S
```

## Three scheduler ideas worth naming

**Chunked prefill.** A 30,000-token prompt would freeze every decoding user for a whole prefill. Chunking splits the prefill into pieces (for example 512 tokens) and mixes one piece into each decode step, so streams keep flowing. vLLM turns it on by default.

**Preemption.** If running sequences grow and the KV pool runs out, the scheduler pauses a sequence, frees its blocks and later recomputes them (or swaps them to CPU memory). Users see a stall. A small free-memory **watermark** before admitting new work keeps preemption rare.

**Prefill/decode disaggregation.** Large deployments run prefill and decode on different GPU pools, then move the KV cache between them (vLLM ships KV connectors for this, such as NIXL and Mooncake). Prefill pools can be tuned for maths, decode pools for memory, and a long prompt never stalls decode.

## The knob you will touch most: max batch size

A bigger batch means more total tokens per second but a slower step, so each user's TPOT rises. A good default is the largest batch whose step time still meets your TPOT target. Lab 3's exercise has you compute exactly that.

| Setting | vLLM flag | Turn it up when | Turn it down when |
|---|---|---|---|
| Max sequences per step | `--max-num-seqs` | GPUs are idle and TPOT is well under target | TPOT misses the target |
| Max tokens per step (prefill chunk budget) | `--max-num-batched-tokens` | TTFT is high under load | Streams stutter while long prompts arrive |
| KV memory share | `--gpu-memory-utilization` | You see preemptions | Out-of-memory errors at start |

Flag names change between releases: check `vllm serve --help` for your version.

## In the lab

[Lab 3](../labs/README.md#lab-3-batching) runs static against continuous batching, then shows paged attention against contiguous reservation when the KV pool is small. The exercise asks you to write `step_ms()`, `decode_throughput()` and `best_batch_under_tpot()`.

## Key terms

**Continuous batching**, **chunked prefill**, **preemption**, **watermark**, **disaggregated serving**. See the [glossary](../glossary.md).

## Check yourself

1. Why does static batching hurt TTFT even when the GPU is fast?
2. Long PDF uploads make every other user's stream stutter. Which scheduler feature helps?
3. You see preemptions in the logs at peak. Name two fixes.

<details><summary>Answers</summary>

1. A new request waits for the whole current batch to finish, and that batch runs as long as its longest answer.
2. Chunked prefill: the long prompt is processed in slices mixed into decode steps, so it never blocks them for long.
3. Any two of: give the KV cache more memory, use an fp8 KV cache, lower the max batch size, add replicas, cap context length.

</details>
