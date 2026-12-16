# Deep dive: tokenomics and inference engineering

> Used in stages 2, 3, 6 and 8. What a token costs, where the time goes when a model answers, and the
> levers that change both. For the full course on this, see [Inference Engineering](../../inference-engineering/README.md).

## 1. The cost of one call

```
cost = input_tokens        x input price
     + cache_write_tokens  x cache write price
     + cached_read_tokens  x cache read price
     + output_tokens       x output price        (prices per million tokens)
```

Output tokens cost several times more than input tokens, and agents send the same long system prompt and
tool list on every call. Those two facts explain most of the levers below.

### Claude list prices we checked (USD per million tokens, 2026-12-16)

| Model | Model ID | Input | Cache write (5 min) | Cache write (1 h) | Cache read | Output |
|---|---|---|---|---|---|---|
| Claude Fable 5.2 | `claude-fable-5-2` | 8.00 | 10.00 | 16.00 | 0.20 | 40.00 |
| Claude Opus 5.5 | `claude-opus-5-5` | 4.00 | 5.00 | 8.00 | 0.20 | 20.00 |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | 2.00 | 2.50 | 4.00 | 0.10 | 10.00 |
| Claude Haiku 5.5 (prompts up to 100K tokens) | `claude-haiku-5-5` | 0.10 | 0.125 | 0.20 | 0.01 | 0.50 |
| Claude Haiku 5.5 (prompts over 100K tokens) | `claude-haiku-5-5` | 0.50 | 0.625 | 1.00 | 0.05 | 2.50 |

The Batch API takes 50% off for work that can wait up to a day. These are Anthropic API list prices;
cloud platforms publish their own. **Prices change: check the [pricing page](https://platform.claude.com/docs/en/about-claude/pricing)
before you use them, and write the date next to every number.** The table is in code in
[`labs/solutions/lab02.py`](../labs/solutions/lab02.py), so one edit updates every lab.

## 2. The levers, cheapest first

| Lever | What it does | Brightly Bank effect (lab 2) |
|---|---|---|
| Prompt caching | Pay about a tenth of the input price for the repeated prefix (system prompt, tools) | $920,700 -> $314,100 a month for the same traffic |
| Shorter output | Ask for short answers in a controlled style (STE) and cap `max_tokens` | Output is the expensive side; see [concise output](../../inference-engineering/lessons/08-concise-output.md) |
| Routing | A small model decides, a mid model answers, the largest model only where evals show it is needed | Sonnet 5.5 for everything $373,500; Haiku routes and Sonnet answers $314,100 |
| Batch | 50% off for overnight summaries, evals, back-office work | Evals and nightly reports |
| Trim context | Send the tools and history this turn needs, not all of them | Fewer input tokens and faster prefill |
| Limits | Calls per turn, tokens per session, cost alerts | Stops the runaway loop (stage 2 drill) |
| Self-host | Fixed cost instead of per-token, above a break-even volume | Pays off only at high, steady volume; you also run it |

Judge a change by **cost per resolved contact**, not cost per call. A cheaper model that resolves fewer
contacts, or needs more turns, can cost more in total.

## 3. Self-hosted cost per million tokens

```
cost per million output tokens = GPU cost per hour / (tokens per second x 3,600 x utilisation) x 1,000,000
```

Lab 2's example uses a $4-an-hour GPU making 2,000 tokens a second at 50% utilisation: about $1.11 per
million output tokens. Both numbers are assumptions to replace with your own quote and your own load test
(stage 6). Then add the fixed costs: engineers, on-call, idle capacity in other zones, upgrades. Lab 2's
break-even against Sonnet 5.5 output, with $20,000 a month of fixed cost, is about 2,250 million output
tokens a month. Below that, the API is cheaper. Privacy, not price, is usually why banks self-host.

## 4. Where the time goes: prefill and decode

```mermaid
flowchart LR
    P["Prefill<br/>read the whole prompt at once<br/>(compute-bound)"] --> T1["First token<br/>TTFT"]
    T1 --> D["Decode<br/>one token at a time<br/>(memory-bound)"]
    D --> END["Last token<br/>end-to-end latency"]
```

- **TTFT** (time to first token) grows with prompt length and with queueing. Long system prompts, long
  histories and big tool lists all add to it. Caching helps here too on providers that support it.
- **TPOT** (time per output token) depends on the model size, the hardware and how many requests share the
  GPU. End-to-end latency is about TTFT + output tokens x TPOT, so **every output token you remove is
  latency you remove**.
- **Continuous batching** lets the server add and remove requests from the running batch every step. It is
  why throughput rises with more users until the batch is full: the knee you find in stage 6.

## 5. KV cache memory: why context length is a capacity decision

For each token of each request, the server keeps the attention keys and values for every layer:

```
KV bytes per token = 2 (keys and values) x layers x KV heads x head size x bytes per number
```

For a typical 8-billion-parameter model with 32 layers, 8 KV heads, a head size of 128 and 16-bit numbers:
2 x 32 x 8 x 128 x 2 = 131,072 bytes, which is **128 KiB per token**. One request with 8,000 tokens of
context holds about 1 GiB. A GPU with 40 GiB free after the weights holds about 40 such requests at once,
and far more short ones. That is why `--max-model-len` and your prompt lengths decide how many customers
one replica can serve. See [KV cache and memory](../../inference-engineering/lessons/02-kv-cache-and-memory.md).

## 6. Speed-ups you can buy

| Technique | What it does | Price you pay |
|---|---|---|
| Quantisation (FP8, INT8, 4-bit) | Smaller weights and KV cache: more requests per GPU, often faster | Possible quality loss: run the evals |
| Prefix caching (self-hosted) | Reuse the KV cache of a shared prompt prefix | Memory; works only if the prefix is byte-for-byte the same |
| Speculative decoding | A small draft model proposes tokens, the big one checks them | Extra complexity; gains depend on the workload |
| Tensor parallelism | Split one model across GPUs | More GPUs per replica; needs fast links between them |

Details in [speed-ups](../../inference-engineering/lessons/04-speed-ups.md) and
[serving choices and cost](../../inference-engineering/lessons/06-serving-choices-and-cost.md).

## 7. Tokens per minute: the limit you hit before the GPUs

Stage 3's sizing gives about 67 million tokens a minute at Brightly Bank's peak on the enterprise API.
Providers set rate limits in requests and tokens per minute per organisation or deployment. Ask for the
increase weeks before launch, spread load across regions or platforms if you must, and alert at 70% of the
limit.

## Check yourself

1. Why does prompt caching save so much in an agent, and what breaks a cache hit?
2. A change makes answers 40% longer. Name two things that get worse, not just one.
3. Using the formula above, how much KV cache does one 2,000-token request need on the 8B model?
