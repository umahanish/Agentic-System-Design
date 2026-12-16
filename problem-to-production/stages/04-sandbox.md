# Stage 4: Sandbox setup

> Goal: a safe place where anyone on the team can run the whole agent, with a real model-serving stack, in
> one command, with no real customer data and no way to touch production.

| Time | Roles in the room | You need | You leave with |
|---|---|---|---|
| 3 hours, hands-on | Engineers, platform or SRE, security for the network rules | Stage 3 design, Docker, a laptop | A running sandbox: mock model, open-weight model on vLLM, the agent, a smoke test, synthetic data, a model card |

## The story so far

The design is approved. Before anyone writes agent logic, Brightly Bank's platform engineer builds the
sandbox: the same model API the agent will use in production, served by the same software (vLLM), with the
same container hardening, on a laptop. Production is a bigger copy of this, not a different thing.

## Why this stage exists

Most first-week failures with self-hosted models are not about the model. They are memory, versions,
permissions and network. We hit three of them building this course (2026-12-16, vLLM 0.35.0 CPU image):

1. **The server died at start with an out-of-memory error.** vLLM reserves memory for the KV cache, the
   per-request store of attention keys and values, up front. The CPU image's default was larger than the
   sandbox could give it. Fix: `VLLM_CPU_KVCACHE_SPACE=1` (GiB). On a GPU the same lesson is
   `--gpu-memory-utilization` and `--max-model-len`: a longer maximum context means fewer requests fit.
2. **The server refused the model: unsupported attention head size.** Our first tiny model had a head size
   of 16, which the CPU attention kernels don't support. Fix: a head size of 64. The real-world version:
   a new model architecture that your pinned vLLM version doesn't support yet.
3. **The hardened server crashed while warming up.** As a non-root user with a read-only root file system,
   vLLM failed: it compiles kernels into `/tmp` at start-up and runs them. Fix: writable `/tmp` and home
   folders that allow running code (`--tmpfs /tmp:exec`, or an `emptyDir` in Kubernetes). Security settings
   are part of the system you test, not a layer you add after.

All three took minutes to fix in a sandbox. Each would have been an outage if found during a production
rollout. That is the job of this stage: **meet the failures on a laptop**.

## Steps

1. **Pin everything.** Image tags (better, digests), Python packages, the model's exact revision. Our
   sandbox pins `vllm/vllm-openai-cpu:v0.35.0`. "Latest" is how two engineers get two different bugs.
2. **Start with a mock model.** [`deploy/mock-llm/`](../deploy/mock-llm/) speaks the same OpenAI-compatible
   API as vLLM and most gateways, runs anywhere, and can inject latency, errors, rate limits and queueing.
   It makes tests fast and drills repeatable.
3. **Serve a real open-weight model.** [`deploy/tiny-model/`](../deploy/tiny-model/) builds a tiny
   Llama-style model with random weights (no download, no licence questions) so the whole stack, vLLM,
   tokenizer, KV cache, metrics, runs on a CPU. Its answers are nonsense; its plumbing is real.
4. **Bake the model into an image, or mount it read-only.** In production the model weights are part of the
   release: same digest in preprod and production. Never let a pod download weights at start
   (`HF_HUB_OFFLINE=1`): it is slow, fragile and a supply-chain hole. See the
   [model supply chain](../deep-dives/model-supply.md).
5. **Harden the containers from day one.** Non-root where the image allows it, read-only root file system,
   all Linux capabilities dropped, `no-new-privileges`, ports bound to 127.0.0.1, an API key on the model
   server. Read [`compose.yaml`](../deploy/compose/compose.yaml): every line has a reason.
6. **Make synthetic data.** Fake customers, fake card numbers that pass the Luhn check, fake transactions.
   Real customer data never enters the sandbox, not even "just one export".
7. **Write the smoke test** (lab 4) and run it against every model endpoint. It becomes the first check in
   CI, the readiness probe's big brother, and the first command in the runbook.
8. **Write the model card.** Which model, which revision, which licence, what it was tested for, what it
   must not be used for. [Template](../templates/model-card.md).
9. **Fence the sandbox.** No route to production networks or real core banking; tool servers point at
   stubs. If the agent goes wrong here, it can only hurt fake data.

```mermaid
flowchart LR
    DEV[Engineer laptop] --> A[Agent<br/>bank demo]
    A --> M1[mock-llm<br/>:8000]
    A --> M2[vLLM CPU<br/>tiny model :8001]
    A --> T[Tool stubs<br/>synthetic data]
    T -.x PROD[(Production<br/>systems)]
    S[Smoke test<br/>lab 4] --> M1 & M2
```

## Deliverables

| Deliverable | Where |
|---|---|
| One-command sandbox | [`deploy/compose/compose.yaml`](../deploy/compose/compose.yaml) and [`deploy/README.md`](../deploy/README.md) |
| Smoke test | [`labs/p2p/smoke.py`](../labs/p2p/smoke.py), built on lab 4 |
| Model card | [model-card.md](../templates/model-card.md), [worked example](../worked-example/04-sandbox.md#model-card) |
| Environment and secrets plan | [worked example](../worked-example/04-sandbox.md#environments) |

## Hands-on: lab 4, talk to a model server like production does

Without Docker (2 minutes):

```bash
cd labs
python3 run_stage.py 4          # starts the mock in-process and smoke-tests it
python3 check.py lab04          # chat_request(), read_chat_response(), metric_total()
```

With Docker and a real vLLM server on your CPU (about 10 minutes, most of it pulling the image):

```bash
cd deploy/tiny-model && python3 make_tiny_model.py      # needs numpy, tokenizers, safetensors
cd ../compose && docker compose --profile vllm-cpu up -d --build
cd ../../labs && python3 -m p2p.smoke --base-url http://127.0.0.1:8001 --model bank-selfhosted
```

The smoke test checks four things: the server is healthy, it serves the model you expect, a chat request
returns tokens with a sensible finish reason, and the metrics counter moved. If any of them fails in
production, nothing else matters.

**Try this (failure drill):** remove `VLLM_CPU_KVCACHE_SPACE` from the vllm-cpu service and start it again.
Read the logs with `docker compose logs vllm-cpu`. Find the line that tells you why it died, and write the
runbook entry for it.

**Optional, needs a GPU:** the `vllm-gpu` profile serves a small real open-weight model. We could not test
it in the course sandbox (no GPU); see [sources](../sources.md#what-we-could-not-test).

## Exit gate

- [ ] `docker compose up` gives a new joiner a working sandbox in under 15 minutes
- [ ] Every image and package pinned; model revision recorded in the model card
- [ ] The smoke test passes against the mock and against a real serving stack
- [ ] Containers hardened as in the compose file; model server needs an API key
- [ ] Only synthetic data; no network path to production
- [ ] The two failure drills written up as runbook entries

## Common mistakes

| Mistake | What to do instead |
|---|---|
| A shared "dev" environment with a copy of production data | Synthetic data, one sandbox per engineer |
| Downloading weights when the pod starts | Bake them into the image or a read-only volume, by digest |
| Testing only against the enterprise API | Test the self-hosted path too: it is the one you operate |
| `latest` tags | Pin versions now; upgrade on purpose, with evals |

## Go deeper

- [Deploy: the model tier](../deploy/README.md), the ladder from mock to Kubernetes
- [Model supply: from open-weight to enterprise models](../deep-dives/model-supply.md)
- [Inference Engineering: KV cache and memory](../../inference-engineering/lessons/02-kv-cache-and-memory.md),
  [serving choices and cost](../../inference-engineering/lessons/06-serving-choices-and-cost.md)
- [Repo deploy kit](../../deploy/README.md) for the agent tier, and the [bank agent demo](../../agent-demos/banking-agent-demo/)

## Check yourself

1. Why does a longer `--max-model-len` mean fewer requests can run at once?
2. Name three ways a model download at pod start can hurt you.
3. Which four checks does the smoke test make, and what failure does each one catch?
