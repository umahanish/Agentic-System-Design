# Lesson 6: Serving choices and cost

> **Goal:** decide between a hosted API and self-hosted open models, and price either option per request.

## The idea in one minute

There are two ways to get tokens:

- **A hosted API** (for example the Claude API): pay per token, no GPUs to run, the provider does everything in lessons 1 to 5 for you. Your levers are prompt caching, batch processing, model choice and output length.
- **Self-hosting** open-weight models with an engine such as vLLM or SGLang: pay per GPU hour whether or not traffic arrives, and run the scheduler, quantization, scaling and on-call yourself.

## The engines, as of December 2026

| Engine | What it is | Notes |
|---|---|---|
| **vLLM** | Open-source serving engine, paged attention, continuous batching | Latest release seen: v0.33.0 (November 2, 2026). Speculative decoding (EAGLE, MTP, n-gram), fp8 and NVFP4 KV cache, prefix caching, KV connectors for disaggregated serving |
| **SGLang** | Open-source serving engine with RadixAttention prefix sharing | Strong on shared-prefix and structured-output workloads |
| **TGI** (Hugging Face Text Generation Inference) | Earlier popular engine | **In maintenance mode.** Its own README recommends vLLM, SGLang, llama.cpp or MLX for new work |
| **llama.cpp, Ollama** | Local and edge inference, CPU or small GPU, GGUF quantization | Great for laptops and the labs' optional real path |

All of them expose an **OpenAI-compatible** HTTP endpoint, which is how `labs/infer/realpath.py` talks to them.

## API cost: the levers stack

![Cost levers](../assets/cost-levers.svg)

Claude API list prices, US dollars per million tokens, checked on the Claude pricing page on December 13, 2026:

| Model | Input | Cache write (5 min) | Cache read | Output |
|---|---|---|---|---|
| Claude Fable 5.2 | 8.00 | 10.00 | 0.20 | 40.00 |
| Claude Opus 5.5 | 4.00 | 5.00 | 0.20 | 20.00 |
| Claude Sonnet 5.5 | 2.00 | 2.50 | 0.10 | 10.00 |
| Claude Haiku 5.5 | 0.10 | 0.125 | 0.01 | 0.50 |

- Haiku 5.5 prompts over 100K tokens cost $0.50 / $2.50.
- 1-hour cache writes cost 2× the input price.
- The **Batch API** halves every price, and it stacks with caching. Results come back within 24 hours, so it suits evals, back-fills and nightly jobs, not live chat.
- **Fast mode** (Opus 5.5 at $8 / $40, Fable 5.2 at $16 / $80) gives up to 2.5× faster output tokens per second. It does not shorten TTFT, does not work with Batch, and requests at different speeds do not share a cache.

Prices change: check the [pricing page](https://platform.claude.com/docs/en/about-claude/pricing) before you budget.

```mermaid
flowchart TD
    Q[A request type] --> L{Can it wait<br/>minutes or hours?}
    L -- yes --> B[Batch API: 50% off]
    L -- no --> S{Same long prefix<br/>on every call?}
    B --> S
    S -- yes --> C[Prompt caching:<br/>reads at 2.5 to 10% of input price]
    S -- no --> M
    C --> M{Does a smaller model<br/>pass your evals?}
    M -- yes --> R[Route this request type<br/>to the smaller model]
    M -- no --> K[Keep the bigger model;<br/>lower effort or output length]
```

## Self-hosted cost

```
USD per 1,000 requests = (GPU hourly price × GPUs ÷ 3,600) ÷ (requests per second at the SLO × utilization) × 1,000
```

The two numbers that decide it are **requests per second at your SLO** (from a load test, lesson 5) and **utilization** (the share of paid hours that real traffic uses). Traffic has peaks and nights, so 30 to 60% is common unless you share GPUs across many workloads.

GPU hourly prices vary a lot by cloud, region and commitment, so the lab takes them as an input. Use your own quote.

## A fair comparison

| Question | API | Self-hosted |
|---|---|---|
| Which model quality do you need? | The best available models | Open-weight models only |
| Cost at low or spiky traffic | You pay only for tokens | You pay for idle GPUs |
| Cost at high, steady traffic | Linear in tokens | Can be lower per token, if utilization is high |
| Data residency, air-gapped sites | Check the provider's regions and cloud options | Full control |
| People | None for serving | Engineers for upgrades, scaling, incidents |

Compare cost **only between options that pass your evals**. An 8B open model that fails half your tasks is not cheaper than Claude Haiku 5.5 that passes them. [Lesson 9](09-token-economics.md) turns this into numbers: value per task, then value minus token cost.

## In the lab

[Lab 6](../labs/README.md#lab-6-cost) prices the same request profile on every Claude model with and without caching and batching, then on a simulated self-hosted replica. The exercise asks you to write `api_cost_usd()`, `cached_cost_usd()` and `self_hosted_per_mtok()`.

## Check yourself

1. Your nightly job summarises 200,000 tickets with the same 4,000-token instructions. Name two levers and their combined effect on input cost for the instructions.
2. Why does a self-hosted price per million tokens mean little without a utilization number?
3. When would fast mode be the right choice?

<details><summary>Answers</summary>

1. Batch (50% off) and prompt caching (cached reads at 5% of input on Sonnet 5.5): together the cached instructions cost about 2.5% of the plain price.
2. You pay for every GPU hour. At 20% utilization the real cost per token is three times the cost at 60%.
3. When output speed matters to the user or the agent loop (long answers, many sequential calls) and the extra price is worth it. It does not help a slow first token.

</details>
