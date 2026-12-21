# Step 14: Scaling to 1 million users

[Blueprint](../README.md) · previous: [13 Pipelines](13-pipelines.md) · next: [15 Observability](15-observability-slos-cost.md)

**Goal:** turn "1 million users" into numbers you can build and test against: turns a second at peak,
pods, GPUs, and tokens a minute of model quota, then scale on the right signal for each tier.

## From customers to infrastructure

"1 million users" is not a design input; the busiest minute is. `tools/size_for_1m.py` does the
arithmetic with the same functions as Problem to Production lab 3, from assumptions you can change:

```bash
python3 production-llm-blueprint/tools/size_for_1m.py
```

| Brightly Bank, default assumptions | Value |
|---|---|
| Customers | 1,000,000 |
| Share active on a day, sessions each, turns each | 20%, 1.5, 6 |
| Turns a day | 1,800,000 |
| Peak turns a second (payday: 6 times the average) | 125 |
| Turns in flight at peak (Little's law, 4 seconds a turn) | 500 |
| Agent pods at peak (50 turns each, a third spare) | 15 |
| vLLM GPU replicas for the 5% card-data turns, zone-safe over 3 zones | 9 |
| Managed Claude, input tokens a minute at peak | about 107 million |
| Managed Claude, output tokens a minute at peak | about 5.3 million |

Every row is an assumption until your load test and your first month of traffic replace it. Change a
flag and re-run; for example `--peak 8` for a promotion day.

**The number that surprises teams is the last two rows.** The default Bedrock quota on the
`bedrock-mantle` endpoint is 2 million input tokens a minute. Three levers close the gap, in this order:
prompt caching (a stable system prompt and tool list are read from cache at a fraction of the price; check
how your platform counts cached tokens against quota), routing simple turns to a small model, and a
quota increase asked for weeks before launch, in writing, for the number above.

## Scale each tier on its own signal

| Tier | Scale on | Why not CPU | File |
|---|---|---|---|
| Gateway | Requests a second | Mostly network | Your gateway's HPA |
| Agent pods | Turns in flight per pod (`agent_inflight_requests`) | The agent waits on the model; CPU stays low while users wait | `deploy/k8s/base/hpa.yaml`, `deploy/k8s/addons/prometheus-adapter-rules.yaml` |
| vLLM | Requests waiting for a GPU slot (`vllm:num_requests_waiting`) | GPU use is high long before the queue grows; the queue is what users feel | `k8s/platform/scaling/vllm-scaledobject.yaml` |
| Nodes | Pending pods | | Karpenter (EKS), cluster autoscaler (AKS, GKE) |
| Managed model | Quota (tokens and requests a minute) | You cannot autoscale someone else's quota | A quota request |

GPU replicas take minutes to start (a node, a large image, weights into GPU memory). Lab 8 simulates the
morning peak and shows the trade-off: too few warm replicas and the queue breaks the SLO before new ones
are ready; too many and you pay for idle GPUs. Bake weights into the image and pre-pull it to shorten
the cold start, and scale up fast but down slowly (the ScaledObject waits 10 minutes before giving a
GPU back).

![GPU autoscaling: warm replicas against queue and cost](../assets/gpu-autoscaling.svg)

Both scalers read Prometheus over HTTPS and check its certificate against the platform CA (step 06):
KEDA through the `prometheus-tls` ClusterTriggerAuthentication, the HPA through prometheus-adapter. If
scaling stops, look for certificate errors in their logs before anything else.

## Protect the system from its own success

- **Rate limits per customer** at the gateway, shared across pods through Redis, and a daily token budget
  per customer in the agent (`RATE_LIMIT_PER_MINUTE`, `DAILY_TOKEN_BUDGET`).
- **Back-pressure:** each agent pod caps turns in flight (`MAX_INFLIGHT`) and answers 503 with
  `Retry-After` beyond it, so it never takes more than it can finish.
- **Caching:** the semantic cache answers repeated questions (opening hours, rates) without a model call.
- **Graceful degradation:** if the self-hosted model is saturated, queue card-data turns or hand them to a
  person; never route them to the managed model, because that breaks the residency rule.
- **Zones:** three of everything, spread with topology constraints, and PodDisruptionBudgets so upgrades
  never take a tier below capacity.

## Do it

1. Run `size_for_1m.py` with your own assumptions; put the numbers in the capacity template
   (`problem-to-production/templates/capacity-and-cost.md`).
2. Set the HPA maximum for the agent and the ScaledObject maximum for vLLM from them; check node pool
   maximums and GPU quota can hold both.
3. Ask for model quota.
4. Load test (step 12) in steps to 1.5 times peak: first with the mock model, then briefly with the real
   one. Record the knee, then tune `MAX_INFLIGHT`, the HPA target and the KEDA threshold from it.
5. Run lab 8 with your measured cold start.

## Check it worked

```bash
kubectl -n agent-banking get hpa agent -w                     # replicas rise with the load test, then fall
kubectl -n model-serving get scaledobject vllm                # READY True, ACTIVE during load
kubectl get nodes -L workload -w                              # GPU nodes join, then leave after the cooldown
```

## Common mistakes

- **Scaling the model tier on CPU.** It reacts late or never.
- **Sizing from the daily average.** Size from the busiest minute.
- **Forgetting the managed model's quota.** The cluster scales; the quota does not.
- **Load testing only with the mock.** It proves the plumbing, not the model's latency under load.

## Best-practice checklist

- [ ] A written sizing from customers to turns a second, pods, GPUs and tokens a minute
- [ ] Each tier scales on its own signal; nodes and quotas can hold the maximum
- [ ] Per-customer limits, back-pressure and caching in place
- [ ] Model quota granted in writing for the peak
- [ ] Load test to 1.5 times peak passed against the SLOs
