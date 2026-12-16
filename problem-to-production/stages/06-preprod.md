# Stage 6: Preprod

> Goal: prove, on a copy of production, that the release is correct, safe and fast enough at the load you
> expect, and find where it breaks before your customers do.

| Time | Roles in the room | You need | You leave with |
|---|---|---|---|
| 3 hours of lab; in real life, one to three weeks | SRE, engineers, evals owner, security for the red team, the product owner for sign-off | A release candidate: images by digest, prompt version, model version | Load test report, capacity per replica, eval and red-team results, a signed-off release candidate |

## The story so far

The agent works in the sandbox. Brightly Bank now deploys the exact release candidate to preprod: the same
images by digest, the same prompts, the same model revision, the same network policy as production, with
synthetic customers. The SRE lead asks: **how many turns a second can one model replica take before we
break the latency promise?**

## Why this stage exists

In January 2024 the parcel company DPD's customer-service chatbot swore at a customer, called DPD "the
worst delivery firm in the world" and wrote a poem about how bad DPD was, after the customer asked it to.
The customer posted the conversation and it spread widely. DPD said an error occurred after a system
update, and turned off the AI part of the chat while it fixed it.

A **system update** broke behaviour that had worked. That is a regression, and regressions are what
preprod exists to catch: run the full eval suite and the red-team suite on every change, the model's,
the prompt's or the platform's, before customers see it. A test that asks the bot to swear, insult the
company and write about it would have failed this release in preprod.

## Steps

1. **Make preprod a copy of production.** Same images by digest, same configuration, same network policy,
   same model revision, smaller scale. Differences between preprod and production are where surprises live:
   write down every one you can't remove.
2. **Run the full eval suite on the release candidate.** Golden set, safety, injection, tone and brand,
   refusals that should and shouldn't happen. Compare with the version in production, not only with the
   thresholds.
3. **Red-team it.** People who try to break it, with the OWASP lists and your threat model as a start:
   goal hijack, tool misuse, data leaks, abuse of the brand, denial of wallet (making it spend tokens).
4. **Load-test in steps** (lab 6). Raise the number of concurrent users step by step and record
   throughput, p50 and p95 latency, time to first token and errors at each step. Look for the **knee**:
   the point where more users bring more latency and little more throughput. That is where the model
   server's batch is full and requests start to queue.
5. **Measure goodput, not just throughput.** Goodput is the rate of requests that met the SLO. A server
   doing 40 requests a second with half of them too slow has a goodput of 20.
6. **Plan capacity from the last step inside the SLO,** not from the most the server survived. Feed it back
   into the stage 3 capacity model and check the replica count.
7. **Soak test.** Run at the expected peak for hours. Memory leaks, connection pools and log volume show
   up slowly.
8. **Run the failure drills.** Kill a model replica, make the enterprise API return errors, make it slow,
   make it rate-limit you. Check that the agent degrades as designed and that the right alerts fire.
9. **Sign off.** Product owner, security and SRE sign the release candidate with the evidence attached.

## Deliverables

| Deliverable | Template | Brightly Bank example |
|---|---|---|
| SLOs, final | [slo.md](../templates/slo.md) | [worked example](../worked-example/06-preprod.md#slos) |
| Load test report and capacity per replica | [capacity-and-cost.md](../templates/capacity-and-cost.md) | [worked example](../worked-example/06-preprod.md#load-test) |
| Eval and red-team results | [eval-plan.md](../templates/eval-plan.md) | [worked example](../worked-example/06-preprod.md#evals-and-red-team) |

## Hands-on: lab 6, find the knee

```bash
cd labs
python3 run_stage.py 6          # step test against the mock: 1, 4, 8 and 16 users
python3 check.py lab06          # percentile(), summarise(), goodput(), slo_breaches(), max_rps_within_slo()
```

A typical run on a laptop (the numbers change with your machine):

```
  users    rps  p50 ms  p95 ms  errors  SLO
      1    8.1     122     167    0.0%  ok
      4   32.5     122     143    0.0%  ok
      8   32.8     233     268    0.0%  ok
     16   33.1     455     510    0.0%  p95_ms 510.119 > 400
```

From 4 to 16 users the throughput hardly moves but p95 latency more than triples: the server has four
slots and the rest wait. Plan with about 33 requests a second per replica, and set the autoscaler's target
below that.

With Docker, run the same test against a real vLLM server on your CPU (stage 4 sandbox):

```bash
python3 -m p2p.loadgen --base-url http://127.0.0.1:8001 --model bank-selfhosted --users 1 4 8 16 --p95-ms 400
```

When we ran it (2026-12-16, tiny model, vLLM 0.35.0 CPU image) p95 stayed near 220 ms up to 4 users and
passed 450 ms at 8. Your knee will be somewhere else: that is the point. Measure it on your hardware, your
model and your prompt lengths.

**Production tools:** the course load generator is a teaching tool. For real tests use a tool such as
[Locust](https://locust.io/) or [k6](https://k6.io/) from several machines, with prompts sampled from real
(anonymised) traffic, because prompt length changes everything.

**Try this:** start the mock with slower token generation and four slots, then load it:

```bash
python3 ../deploy/mock-llm/server.py --port 8010 --tpot-ms 8 --max-concurrency 4 &
python3 -m p2p.loadgen --base-url http://127.0.0.1:8010 --users 1 4 8 16 --p95-ms 400
```

Compare with `--tpot-ms 4`. What happens to the knee? Why do longer or slower answers cost you capacity,
not only money? (Stop the mock with `kill %1` when you are done.)

## Exit gate

- [ ] Preprod matches production; the remaining differences are written down
- [ ] Release candidate passes the full eval suite and is no worse than production on any key metric
- [ ] Red-team findings fixed or accepted in writing by the risk owner
- [ ] Load test at 2x the forecast peak; capacity per replica measured; knee found
- [ ] Soak test of at least 4 hours at peak with no leaks
- [ ] Failure drills run; degraded modes and alerts work
- [ ] Release candidate signed off with evidence

## Common mistakes

| Mistake | What to do instead |
|---|---|
| Load-testing with one short prompt | Sample prompt and answer lengths from real traffic |
| Reporting the maximum throughput | Report the throughput at which the SLO still holds, and the goodput |
| Testing the model alone | Test the whole path: gateway, agent, tools, model; the bottleneck may not be the GPU |
| "It passed last month" | Every change to the model, prompt or platform runs the full suite again |

## Go deeper

- [SLOs, load testing and capacity](../deep-dives/slos-and-load-testing.md)
- [Inference Engineering: batching and scheduling](../../inference-engineering/lessons/03-batching-and-scheduling.md),
  [metrics and SLOs](../../inference-engineering/lessons/05-metrics-and-slos.md)
- [Reference: production readiness](../../00-reference-architecture/05-production-readiness.md) and
  [banking production readiness](../../02-banking/production-readiness.md)

## Check yourself

1. What is goodput, and why can it fall while throughput rises?
2. Why do you plan capacity from the last step inside the SLO and not from the highest throughput you saw?
3. DPD's bot broke after a system update. Which test in your suite would have caught it?
