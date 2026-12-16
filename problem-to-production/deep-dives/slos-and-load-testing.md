# Deep dive: SLOs, load testing and capacity

> Used in stages 3, 6 and 7. How to turn "fast and reliable for millions" into numbers you can measure,
> test and alert on.

## 1. SLI, SLO, error budget

- An **SLI** (service level indicator) is a measurement: the share of turns that got a correct answer in
  under 4 seconds.
- An **SLO** (objective) is a target for it over a window: 99.9% over 30 days.
- The **error budget** is what the SLO allows to go wrong: 0.1% of 45 million turns is 45,000 bad turns a
  month. While budget remains, ship changes. When it runs out, slow down and fix reliability.

### SLOs for an agent

| SLI | Brightly Bank SLO | How you measure it |
|---|---|---|
| Availability: turns that got an answer, not an error | 99.9% / 30 days | Gateway and agent metrics |
| Latency: time to first token | p95 under 1.5 s | Streaming metric at the agent |
| Latency: full turn | p95 under 6 s | Trace duration per turn |
| Quality: sampled live turns that pass the eval rubric | 95% / 7 days | Daily scored sample |
| Safety: policy violations | 0 tolerated; each one is an incident | Eval sample and alerts |
| Cost: model cost per conversation | under $0.02 / 7 days | Cost tracker |

Quality and cost are SLOs too. An agent that answers fast and wrong, or right and at ten times the cost,
is failing.

## 2. Metrics that matter for model serving

| Metric | Meaning | vLLM 0.35.0 name (read from `/metrics` in the sandbox, 2026-12-16) |
|---|---|---|
| TTFT | Time to first token | `vllm:time_to_first_token_seconds` |
| ITL / TPOT | Time between output tokens | `vllm:inter_token_latency_seconds`, `vllm:request_time_per_output_token_seconds` |
| End-to-end latency | Whole request | `vllm:e2e_request_latency_seconds` |
| Queue time | Time waiting before the batch takes it | `vllm:request_queue_time_seconds` |
| Running and waiting requests | Batch fill and queue | `vllm:num_requests_running`, `vllm:num_requests_waiting` |
| KV cache use | How full the cache is (1 = 100%) | `vllm:kv_cache_usage_perc` |
| Prefix cache | Cached prompt tokens reused | `vllm:prefix_cache_hits_total`, `vllm:prefix_cache_queries_total` |
| Tokens | Prompt and generation counters | `vllm:prompt_tokens_total`, `vllm:generation_tokens_total` |

Metric names change between versions: read `/metrics` on the version you pin (the sandbox lets you do
that in a minute). The mock server exposes a few of the same names so the smoke test can check them.

**Autoscale on queue, not CPU.** The GPU is busy whether the batch is full or not. Requests waiting in the
queue and KV cache use say whether you need another replica.

## 3. Little's law and sizing

```
requests in flight = arrival rate x time each request takes
```

104 turns a second at peak, 3 seconds each: 312 turns in flight. Lab 3 walks from customers to replicas:
peak rate, in flight, tokens per second, replicas at a measured rate per replica with 30% headroom, and
enough replicas that losing a whole zone still leaves capacity. The rate per replica comes from your load
test, not a vendor's benchmark.

## 4. Kinds of load test

| Test | Shape | Finds |
|---|---|---|
| Step | Raise users in steps, hold each | The knee; capacity per replica within the SLO |
| Soak | Expected peak for hours | Leaks, slow growth, log volume, cost per hour |
| Spike | Jump from low to 3x peak | Autoscaling lag, cold starts, queueing, rate limits |
| Stress | Past the limit until it fails | How it fails: errors or slow, and whether it recovers |
| Failure | Kill a replica or a zone, fail the provider | Failover, alerts, degraded modes |

Rules: use prompt and answer lengths from real (anonymised) traffic; test the whole path, not only the
model; run the load generator from more than one machine so it isn't the bottleneck; and record goodput,
the rate of requests that met the SLO.

Course tool: `labs/p2p/loadgen.py` (closed loop, for teaching). Production tools: [Locust](https://locust.io/)
(Python, version 2.48.0 on PyPI when we checked on 2026-12-16), [k6](https://k6.io/), or a serving
benchmark from your engine. We did not run Locust or k6 in this module.

## 5. Alerting on the error budget

From the [Google SRE workbook](https://sre.google/workbook/alerting-on-slos/), for a 99.9% SLO:

| Long window | Short window | Burn rate | Action | Budget used before it fires |
|---|---|---|---|---|
| 1 hour | 5 minutes | 14.4 | Page | 2% |
| 6 hours | 30 minutes | 6 | Page | 5% |
| 3 days | 6 hours | 1 | Ticket | 10% |

A burn rate of 1 uses exactly the budget in the window; 14.4 uses 30 days of budget in about 2 days. Both
windows must be over the rate: the long one proves it is real, the short one proves it is still happening.
Lab 7 implements `burn_rate()` and `alert()` with these rules.

## Check yourself

1. Your load test shows 40 requests a second, but 30% of them took longer than the SLO. What is the goodput?
2. Why autoscale on queue length rather than GPU use?
3. Why does the page need both a 1-hour and a 5-minute window to be over 14.4?
