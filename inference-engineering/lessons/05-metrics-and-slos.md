# Lesson 5: Metrics, SLOs and load testing

> **Goal:** measure an inference service the way users feel it, set targets, and find the load where it stops meeting them.

![Latency metrics](../assets/latency-metrics.svg)

## The idea in one minute

"Tokens per second" alone hides the user. Report four numbers, at p50 and p99:

| Metric | What it measures | Users feel it as |
|---|---|---|
| **TTFT** (time to first token) | Queue wait + prefill | "Is it thinking?" |
| **TPOT** (time per output token) | (last token time − first token time) ÷ (tokens − 1) | Reading speed of the stream |
| **ITL** (inter-token latency) | Each individual gap between tokens | Stutters |
| **E2E** (end-to-end) | Request sent to last token | Total wait for a tool call or a full answer |

Two more for the operator:

- **Throughput**: output tokens per second across all users.
- **Goodput**: requests per second that met *both* the TTFT and the TPOT target. This is the number to plan capacity on.

## Why p99 and not the average

Averages hide the queue. When a server is close to full, most requests still look fine and a growing tail waits seconds. An agent that makes eight calls per task hits the slow tail far more often than a single chat turn: the chance that all eight calls avoid the slowest 1% is only about 92%.

## Find the knee

![Load curve](../assets/load-curve.svg)

Run the same workload at increasing request rates. Throughput rises and then flattens. TTFT p99 stays low and then shoots up. The **knee** is the highest rate where 99% of requests still meet the SLO. That is the capacity of one replica.

Simulated, Llama 3.1 8B on one H100, SLO TTFT ≤ 1 s and TPOT ≤ 25 ms (`python3 lab05_metrics.py`):

| Requests/s | TTFT p99 | TPOT p99 | Output tokens/s | Met SLO |
|---|---|---|---|---|
| 8 | 0.31 s | 15 ms | 2,347 | 100% |
| 12 | 1.57 s | 18 ms | 3,198 | 87% |
| 16 | 7.50 s | 18 ms | 3,353 | 27% |

Throughput at 16 requests per second is the highest, and it is useless: three in four users miss the target.

## How to load-test a real server

```mermaid
sequenceDiagram
    participant L as Load generator
    participant S as Inference server
    L->>S: Requests at a fixed rate (Poisson arrivals)
    S-->>L: Stream tokens (record each arrival time)
    L->>L: TTFT, TPOT, ITL, E2E per request
    L->>L: p50 / p99 per rate, goodput at the SLO
    Note over L,S: Repeat at higher rates until p99 breaks the SLO
```

Rules that keep a load test honest:

1. **Use your real prompt and answer lengths.** A test with 100-token prompts says nothing about an agent with 15,000-token contexts.
2. **Warm up first**, then measure. The first requests compile kernels and fill caches.
3. **Use open-loop arrivals** (a fixed request rate), not "send the next request when one finishes". Closed loops hide queueing.
4. **Measure from the client**, including the network and the gateway.
5. **Report the SLO you tested against** next to every capacity number.

Tools: `vllm bench serve` (in vLLM), SGLang's `bench_serving`, or the small streaming timer in this module (`labs/infer/realpath.py`).

## In the lab

[Lab 5](../labs/README.md#lab-5-metrics-and-slos) runs the load sweep and prints the knee. The exercise asks you to write `ttft()`, `tpot()`, a nearest-rank `percentile()` and `meets_slo()`. The optional real path times a live local server or the Claude API with the same metrics.

## Check yourself

1. Two servers both do 3,000 tokens/s. How can one be much worse for users?
2. Why can a load generator that waits for each answer before sending the next make a server look better than it is?
3. Your TTFT p50 is fine but p99 is 9 seconds. What is the most likely cause?

<details><summary>Answers</summary>

1. Throughput says nothing about the tail: one may keep p99 TTFT under a second while the other queues users for many seconds.
2. It never sends more than the server can finish, so a queue never forms and TTFT p99 stays low.
3. Queueing near or past the knee: too few replicas for the peak, or long prompts blocking without chunked prefill.

</details>
