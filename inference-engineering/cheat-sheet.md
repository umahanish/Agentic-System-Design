# Inference engineering cheat sheet

## Formulas

| What | Formula |
|---|---|
| FLOPs per token | ≈ 2 × parameters (+ attention: 4 × layers × heads × head size × context) |
| Weight memory | parameters × bytes (bf16 2, fp8 1, int4 0.5) |
| KV per token | 2 × layers × KV heads × head size × bytes |
| Users at once | KV pool ÷ (KV per token × context length) |
| KV pool | GPU memory × utilisation share − weights − reserve |
| Fastest decode step | weight bytes ÷ memory bandwidth |
| Ridge point | peak FLOPs ÷ bandwidth (H100 bf16 ≈ 295) |
| TTFT | queue + prefill |
| TPOT | (last token time − first) ÷ (tokens − 1) |
| E2E | TTFT + (tokens − 1) × TPOT |
| Speculative tokens per pass | (1 − α^(k+1)) ÷ (1 − α) |
| Speculative speed-up | tokens per pass ÷ (1 + k × draft cost) |
| Self-hosted $ per 1,000 requests | (GPU $/h × GPUs ÷ 3,600) ÷ (req/s at SLO × utilisation) × 1,000 |
| Replicas | ceil(peak output tok/s ÷ (replica tok/s at SLO × headroom)) |
| Agent re-read saved by shorter output | tokens saved per turn × turns × (turns − 1) ÷ 2 |
| Style rule break-even | rule tokens × input (or cache read) price ÷ output price = output tokens it must save per call |
| Value per task (utility) | success rate × value of one successful task |
| Value per million tokens | value per task ÷ tokens per task × 1,000,000 |
| Tokens a day (demand) | users × sessions per user × tasks per session × tokens per task × (1 + retry rate) |
| Peak tokens per second | tokens a day ÷ 86,400 × peak-to-average ratio |
| Blended $ per million tokens (supply) | supply cost a month ÷ tokens a month × 1,000,000 |
| Gross margin (monetization) | (revenue − token cost) ÷ revenue |
| Price for a target margin | cost per task ÷ (1 − target margin) |
| Break-even tasks per seat | seat price ÷ cost per task, rounded down |

## Numbers to remember (checked December 13, 2026)

| Thing | Number |
|---|---|
| H100 SXM | 80 GB, 3.35 TB/s, 989 dense bf16 TFLOPS |
| H200 | 141 GB, 4.8 TB/s |
| B200 | 180 GB, 8 TB/s |
| MI300X | 192 GB, 5.3 TB/s |
| Llama 3.1 8B KV | 128 KiB per token (bf16) |
| Llama 3.3 70B KV | 320 KiB per token (bf16) |
| Claude prompt cache read | 0.025× to 0.1× of input price, by model |
| Claude cache write | 1.25× (5 minutes), 2× (1 hour) |
| Claude Batch API | 50% off, stacks with caching |
| Minimum cacheable prefix | 512 tokens on current Claude models |

## What to do when

| Symptom | First thing to try |
|---|---|
| Slow first token, fine stream | Shorter or cached prompt; more replicas; chunked prefill |
| Slow stream | Smaller batch, fp8 weights, speculative decoding (at low load), faster GPU bandwidth |
| Too few users per GPU | fp8 KV cache, shorter contexts, paged attention, more GPUs |
| p99 explodes at peak | You are past the knee: add replicas, admission control, rate limits |
| Answers too long or output cost too high | An STE style rule in the cached system prompt; check facts kept on an eval set; `effort` for thinking tokens |
| Agent cost too high | Prompt caching on every call, shorter tool results, route easy steps to a smaller model, batch offline work |
| Prefix cache hit rate low | Remove timestamps or IDs from the top of prompts; session affinity across replicas |
| Margin too low | Caching, routing, Batch and shorter output first; then a fair-use limit or a price per heavy task |
| A few users cost more than their seat | Compute break-even tasks per seat; add a usage limit or a usage price |
| An agent loop retries too often or costs too much | Check rules with code (zero tokens), give the retry its previous draft and the exact errors, keep one threshold in prompt and checker, cap the drafts and hand the rest to a person (lab 10) |
| Slow first token from a reasoning model | Hidden thinking counts toward TTFT: run that model once, at the end, after cheap checks; lower `effort` if quality holds |
| An agent loop could run for ever | A circuit breaker: count the retries (lab 10 allows 2), then hand the work to a person |
| Unsure which model to use for a use case | Compare value minus token cost, with success rates from your evals |

## API or self-hosted

| Choose | When |
|---|---|
| Hosted API | You need the best models, traffic is spiky or small, or you have no team to run GPUs |
| Self-hosted | An open model passes your evals, traffic is high and steady, or data must stay on your hardware |
