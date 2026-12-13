# Lesson 2: The KV cache and GPU memory

> **Goal:** size the KV cache, and explain why memory, not maths, decides how many users one GPU can serve.

![The KV cache](../assets/kv-cache.svg)

## The idea in one minute

Attention lets every new token look back at every earlier token. To do that it needs each earlier token's **key** and **value** vectors in every layer. Recomputing them each step would make decode cost grow with the square of the length. So servers keep them: that store is the **KV cache**.

The cache saves compute but costs memory, and it grows with every token of every conversation on the GPU.

## How big is it?

```
KV bytes per token = 2 (K and V) × layers × KV heads × head size × bytes per value
```

| Model (bf16 KV) | Layers | KV heads | Head size | Per token | 128K-token context |
|---|---|---|---|---|---|
| Llama 3.1 8B | 32 | 8 | 128 | 128 KiB | 16.8 GB |
| Same 8B with full multi-head attention (32 KV heads) | 32 | 32 | 128 | 512 KiB | 67 GB |
| Llama 3.3 70B | 80 | 8 | 128 | 320 KiB | 41.9 GB |

Model shapes are from each model's published `config.json`. **Grouped-query attention (GQA)** shares each KV head between several query heads, which is why modern models have 8 KV heads instead of 32 or 64: it cuts the cache by 4 to 8 times.

## Where the memory goes

```mermaid
flowchart LR
    G[GPU memory 80 GB] --> U[Engine may use 90%: 72 GB]
    U --> W[Weights<br/>8B bf16: 16 GB]
    U --> R[Activations, CUDA graphs,<br/>framework: ~4 GB]
    U --> K[KV cache pool<br/>what is left: ~52 GB]
    K --> N[Users at once =<br/>pool ÷ KV per user]
```

For Llama 3.1 8B on one H100 that pool holds about 396,000 tokens: about 198 users with 2,000-token contexts, but only 3 users with 128,000-token contexts. **Long contexts are the most expensive thing an agent can do to an inference server.**

The share the engine may use is vLLM's `--gpu-memory-utilization` setting (0.9 by default). The rest of the arithmetic is the same in every engine.

## Paged attention

Early servers reserved one contiguous slab per request, sized for the longest possible answer. Most of it stayed empty. **Paged attention** (the idea behind vLLM) cuts the KV cache into small fixed blocks, 16 tokens each by default, and hands them out as tokens arrive, like pages in an operating system. A block table maps each sequence to its blocks.

![Paged attention](../assets/paged-attention.svg)

The payoff is fewer wasted bytes, so more sequences in each batch, so more tokens per second. Blocks also make **prefix caching** easy: requests that start with the same system prompt can point at the same blocks (lesson 4).

## Ways to fit more

| Lever | Effect on KV memory | Catch |
|---|---|---|
| Shorter context (trim history, summarise) | Linear saving | Needs care in agents: lose the wrong turn and quality drops |
| fp8 KV cache | Half of bf16 | Small quality risk; measure on your evals |
| GQA / MLA models | 4 to 8 times smaller per token | Chosen when the model is trained, not at serving time |
| Tensor parallelism across GPUs | Pool grows with each GPU | More GPUs and interconnect traffic |
| Preemption and recompute | Frees blocks under pressure | The preempted request is slowed down |

## In the lab

[Lab 2](../labs/README.md#lab-2-the-kv-cache) prints the KV size per token, the memory budget, the number of users at different context lengths and the waste of contiguous allocation versus paging. The exercise asks you to write `kv_bytes_per_token()`, `max_concurrent()` and `blocks_needed()`.

## Key terms

**KV cache**, **grouped-query attention**, **paged attention**, **block table**, **preemption**. See the [glossary](../glossary.md).

## Check yourself

1. Your 8B service serves 190 users with 2K contexts. Product wants 32K contexts. Roughly how many users fit now?
2. Why does paged attention increase throughput even though it does not make any single step faster?
3. Llama 3.3 70B in bf16 needs 141 GB for weights. Will it fit on two H100s?

<details><summary>Answers</summary>

1. 16 times the context, so about 12 users. Plan for many more GPUs, an fp8 KV cache, or shorter context.
2. Less wasted memory means more sequences fit in the KV pool, so each decode step serves a bigger batch.
3. No. Two H100s give 160 GB, about 144 GB usable at 90%, and the weights alone need 141 GB. Use fp8 weights (71 GB) or more GPUs.

</details>
