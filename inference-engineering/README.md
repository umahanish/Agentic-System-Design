# Inference Engineering

How a model turns a prompt into tokens, what that costs, how to make it fast and cheap enough to run agents at scale, and how tokens turn into value and margin. For IT professionals and engineers who build on LLMs and now have to serve them, budget them or choose between a hosted API and their own GPUs.

![Prefill, then decode](assets/token-generation.svg)

> **Why this matters for agents.** An agent makes many model calls per task and re-reads its whole history on each one. Inference speed sets how long the agent takes, and inference cost sets whether it pays for itself. This module gives you the numbers to reason about both.

## The nine lessons

| # | Lesson | You will be able to | Lab |
|---|---|---|---|
| 1 | [How a token is made](lessons/01-how-a-token-is-made.md) | Explain prefill vs decode, TTFT vs TPOT, and why decode is memory-bound | [Lab 1](labs/README.md#lab-1-prefill-vs-decode) |
| 2 | [The KV cache and GPU memory](lessons/02-kv-cache-and-memory.md) | Size the KV cache and the users a GPU can hold; explain paged attention | [Lab 2](labs/README.md#lab-2-the-kv-cache) |
| 3 | [Batching and scheduling](lessons/03-batching-and-scheduling.md) | Explain continuous batching, chunked prefill and preemption | [Lab 3](labs/README.md#lab-3-batching) |
| 4 | [Speed-ups](lessons/04-speed-ups.md) | Choose between quantization, speculative decoding and prefix caching | [Lab 4](labs/README.md#lab-4-speed-ups) |
| 5 | [Metrics, SLOs and load testing](lessons/05-metrics-and-slos.md) | Measure p50/p99 TTFT and TPOT, find the knee, plan on goodput | [Lab 5](labs/README.md#lab-5-metrics-and-slos) |
| 6 | [Serving choices and cost](lessons/06-serving-choices-and-cost.md) | Price a request on the Claude API and on self-hosted GPUs; compare vLLM, SGLang, TGI | [Lab 6](labs/README.md#lab-6-cost) |
| 7 | [Inference for agents at scale](lessons/07-inference-for-agents.md) | Model an agent loop's load, apply caching and routing rules, size a fleet | [Lab 7](labs/README.md#lab-7-agents-at-scale) |
| 8 | [Concise output with a style rule](lessons/08-concise-output.md) | Measure what output length costs in time, money and capacity; cut it with an STE style rule without losing facts | [Lab 8](labs/README.md#lab-8-concise-output) |
| 9 | [Token economics](lessons/09-token-economics.md) | Value a task by use case, forecast token demand and its peak, price supply plans, and check the margin a price leaves | [Lab 9](labs/README.md#lab-9-token-economics) |

**Lab 10** puts lessons 7 to 9 to work: a [clinical STE rewriter agent](labs/lab10/README.md) with a small triage model, a larger rewriting model with a cached prompt, a zero-token Python linter, a reasoning-model audit of the meaning, a circuit breaker after 2 retries and human review. It follows six steps, from model configuration (TTFT and TPOT per node) to a test run, and `--pause` turns it into a classroom demo. It runs offline with no installs, and on LangGraph and the Claude API when you install them.

Then the [capstone](capstone.md): an inference plan for an agent platform, with a rubric.

## Run it in two minutes

No GPU, no API key, no installs beyond Python 3.10 or newer:

```bash
cd inference-engineering/labs
python3 lab01_prefill_decode.py
python3 lab03_batching.py
python3 lab07_agent_capacity.py
python3 lab08_concise_output.py
python3 lab09_token_economics.py
python3 lab10_clinical_ste_agent.py  # the agent lab: offline, no key
python3 lab10_clinical_ste_agent.py --pause  # the same, as a six-step classroom demo
python3 check.py lab01               # after you write the exercise
python3 ../run_all_checks.py         # pre-flight: tests, labs, pictures, links
```

The labs run a small GPU serving simulator built from first principles (memory bandwidth, FLOPs, KV cache, continuous batching). An [optional real path](labs/README.md#optional-real-path) measures a local vLLM, SGLang, llama.cpp or Ollama server, or the Claude API, with the same metrics.

## How the ideas fit together

```mermaid
flowchart LR
    A[Agent calls] --> P[Prefill<br/>compute-bound<br/>sets TTFT]
    P --> D[Decode<br/>memory-bound<br/>sets TPOT]
    D --> KV[(KV cache<br/>limits users per GPU)]
    KV --> B[Batching and paging<br/>more users per step]
    B --> S[Speed-ups<br/>quantize, speculate,<br/>cache prefixes]
    S --> M[Metrics and SLOs<br/>goodput at p99]
    M --> C[Cost and capacity<br/>API vs self-hosted]
    C --> O[Concise output<br/>fewer tokens to decode]
    O --> A
    C --> E[Token economics<br/>value, demand, supply,<br/>margin]
```

## What is in this folder

| File or folder | Use it for |
|---|---|
| [`lessons/`](lessons/) | Nine lessons with animated pictures, Mermaid diagrams, worked numbers and self-check questions |
| [`labs/`](labs/README.md) | Ten labs, exercises with a checker that names the fix, solutions, tests and the optional real path |
| [`visual-guide.md`](visual-guide.md) | Every picture and diagram in one place, for slides |
| [`glossary.md`](glossary.md) | Every term, in one line each |
| [`quiz.md`](quiz.md) | 32 questions with folded answers |
| [`cheat-sheet.md`](cheat-sheet.md) | Formulas, numbers and decision tables on one page |
| [`trainer-guide.md`](trainer-guide.md) | Timings for a one-day or two half-day course, talking points and a 5-minute live demo |
| [`capstone.md`](capstone.md) | The capstone brief and rubric |
| [`sources.md`](sources.md) | Where every spec and price came from, and when it was checked |
| [`run_all_checks.py`](run_all_checks.py) | One command that checks everything before you teach |
| [`prompts/`](prompts/README.md) | Reusable prompt text: the STE style rule for concise output (lesson 8) and its clinical addendum and audit checklist (lab 10) |
| [`tools/`](tools/) | Generators for the pictures and the exercise files |

## Facts, prices and dates

GPU specs, model shapes, Claude API prices and engine status were checked on **December 13, 2026**; Claude API prices were checked again on **December 14, 2026** for lessons 8 and 9 and had not changed. The use cases, values, usage and seat prices in lesson 9 are example inputs, not facts. Sources are in [sources.md](sources.md). Prices and releases change: re-check before you use a number for a budget or a purchase. The pictures that show numbers are computed from the lab code, so `python3 inference-engineering/tools/gen_visuals.py` redraws them after you update a price or a spec.

## Related parts of this repository

- [Scaling to 1 million requests a day](../00-reference-architecture/04-scaling-to-1m-requests.md): capacity, rate limits and cost from the API side.
- [`tools/capacity_calculator.py`](../tools/capacity_calculator.py): the repository's API capacity calculator.
