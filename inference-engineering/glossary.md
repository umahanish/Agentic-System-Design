# Glossary

| Term | Meaning |
|---|---|
| **Arithmetic intensity** | FLOPs done per byte read from memory. Low means memory-bound, high means compute-bound. |
| **AWQ, GPTQ** | Popular int4 weight-quantization methods that use per-group scales and calibration data. |
| **Batch API** | An API mode that processes requests asynchronously (within 24 hours on the Claude API) at half price. |
| **Blended cost per million tokens** | A product's whole supply cost divided by all the tokens it uses, across use cases and models. |
| **Block (KV block)** | A fixed-size chunk of KV cache, 16 tokens by default in vLLM. The unit paged attention hands out. |
| **Block table** | The map from a sequence to the physical KV blocks that hold it. |
| **Chargeback** | Billing internal teams for the tokens their use cases use, from the same numbers as a price. |
| **Circuit breaker (agent loop)** | A rule that stops a retry loop after a set number of tries and hands the work to a person or a fallback, so a model that keeps failing cannot loop and spend. Lab 10 allows 2 retries (3 drafts), then sends the text to human review. |
| **Chunked prefill** | Splitting a long prefill into pieces that are mixed into decode steps, so streams keep flowing. |
| **Compute-bound** | Limited by how fast the GPU does maths. Prefill is usually compute-bound. |
| **Continuous batching** | Re-forming the batch at every step: finished sequences leave, waiting ones join. Also called iteration-level or in-flight batching. |
| **Decode** | The phase that writes the answer one token per step per sequence. Usually memory-bound. |
| **Disaggregated serving** | Running prefill and decode on separate GPU pools and moving the KV cache between them. |
| **Draft model** | The cheap model or heads that propose tokens in speculative decoding. |
| **E2E latency** | Time from sending the request to receiving the last token. |
| **Fast mode** | A Claude API option on some models that raises output tokens per second at a higher price. It does not shorten TTFT. |
| **fp8, int8, int4, NVFP4** | Number formats with fewer bits than bf16, used for weights, activations or the KV cache. |
| **Goodput** | Requests per second that met both the TTFT and the TPOT target. Plan capacity on it. |
| **GQA (grouped-query attention)** | Several query heads share one key/value head, shrinking the KV cache. |
| **Gross margin** | (revenue − cost) ÷ revenue. Lesson 9 uses it after token cost only. |
| **Grounding (of extracted terms)** | Keeping only the items a model extracted that really appear in the source text. Lab 10 drops a term the triage model made up. |
| **Hidden thinking** | Reasoning a model does before it answers, billed as output tokens but not shown. It happens before the first visible token, so it adds to TTFT. Lab 10's Opus 5.5 audit thinks first, so its TTFT is seconds while its TPOT is close to the rewriter's. |
| **Human in the loop** | A step where a person decides, used when automatic checks still fail or a model refuses. Lab 10 sends a document to human review after three drafts. |
| **ITL (inter-token latency)** | Each gap between two streamed tokens. Spikes are felt as stutter. |
| **Knee** | The load above which latency percentiles break the SLO. |
| **KV cache** | Stored key and value vectors of earlier tokens, so attention does not recompute them. |
| **LangGraph** | A Python library for agents built as a state graph: nodes are functions, edges and conditional edges decide which node runs next. Lab 10 runs on it, or on a small standard-library engine with the same calls. |
| **LLM judge** | A model call that grades another model's output. It costs tokens and time on every check; use code for rules a program can check. |
| **Memory-bound** | Limited by how fast the GPU reads memory. Decode is memory-bound. |
| **MBU, MFU** | Model bandwidth utilisation and model FLOPs utilisation: the share of peak bandwidth or maths a step actually uses. |
| **MLA (multi-head latent attention)** | An attention design that stores a compressed latent instead of full K and V, shrinking the KV cache. |
| **OpenAI-compatible endpoint** | The `/v1/chat/completions` HTTP API that vLLM, SGLang, llama.cpp and Ollama all offer. |
| **Output tokens** | The tokens the model writes. Each one is a decode step, and on current Claude models they cost 5× input. Thinking tokens count as output. |
| **p50, p99** | The median and the 99th percentile of a metric across requests. |
| **Paged attention** | Storing the KV cache in non-contiguous blocks handed out on demand, like virtual memory. |
| **Peak-to-average ratio** | Traffic in the busiest hour divided by the daily average. Size supply for the peak. |
| **Preemption** | Pausing a running sequence and freeing its KV blocks when memory runs out; it is recomputed or swapped back later. |
| **Prefill** | The phase that reads the whole prompt in one parallel pass and produces the first token. |
| **Prefix caching** | Reusing the KV cache of a prompt prefix that earlier requests already computed. On the Claude API: prompt caching. |
| **Prompt caching** | The Claude API's prefix cache: cached reads cost a fraction of the input price, writes cost a little more. |
| **Quantization** | Storing numbers in fewer bits to save memory and bandwidth, at some risk to quality. |
| **RadixAttention** | SGLang's prefix cache, organised as a radix tree shared by all requests. |
| **Reducer (graph state)** | A rule for merging a node's update into a state key, such as adding to a list instead of replacing it. |
| **Ridge point** | Peak FLOPs ÷ memory bandwidth. Work below it is memory-bound, above it compute-bound. |
| **Roofline** | A chart of attainable performance against arithmetic intensity, capped by bandwidth and by peak maths. |
| **Session affinity** | Sending all calls of one conversation or agent task to the same replica so its prefix cache stays warm. |
| **SLO** | Service level objective: a target such as "p99 TTFT under 1 second". |
| **Simplified Technical English (STE)** | ASD-STE100, a writing standard from aerospace manuals: short sentences, one idea each, active voice, simple words. Used in lesson 8 as a style rule for shorter output. |
| **Speculative decoding** | A draft proposes several tokens and the target model verifies them in one pass, keeping the agreed run. |
| **State graph** | An agent design where shared state moves through nodes, and a routing function on each edge reads the state to pick the next node. |
| **Style rule** | An instruction in the system prompt that sets how the model writes, such as the STE rule. It costs input tokens on every call, so keep it in the cached prefix. |
| **Tensor parallelism** | Splitting each layer's weights across GPUs so a model that does not fit on one GPU can run, and run faster. |
| **Token demand** | How many tokens a product needs a day and per second at the peak, from users, sessions, tasks and tokens per task. |
| **Token economics** | Lesson 9's four pillars: utility, demand, supply and monetization. |
| **Token monetization** | Turning tokens into revenue and margin: seat prices, usage prices, prices per outcome or chargeback. |
| **Token supply** | Making tokens available at the peak at the lowest cost: API plans or your own GPUs, with the levers of lessons 1 to 8. |
| **Token utility** | What tokens are worth, measured as value per successful task by use case. |
| **TPOT** | Time per output token after the first: (last − first) ÷ (tokens − 1). |
| **TTFT** | Time to first token: queue wait plus prefill. |
| **Utilization** | The share of paid GPU hours that serve real traffic. Drives self-hosted cost. |
| **Value per million tokens** | Value per task ÷ tokens per task × 1,000,000: the most a use case could pay for its tokens. |
| **Watermark** | Free KV memory a scheduler keeps before admitting new requests, to avoid preemption. |
