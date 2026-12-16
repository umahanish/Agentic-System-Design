# Deep dive: model supply, from open-weight models to enterprise APIs

> Used in stages 2, 4 and 8. Where a model comes from, how you change it, how you package it, and how you
> keep the chain from the weights to the running pod trustworthy.

## 1. "Building a model" usually means choosing and adapting one

Very few teams train a large language model from scratch. Climb this ladder one rung at a time and stop
at the first rung that meets your eval thresholds: each rung up costs more and adds more to operate.

| Rung | What you do | When it is enough | What it costs you |
|---|---|---|---|
| 1. Prompt and harness | Instructions, examples, tools, structured output | Most agent work | Prompt reviews and evals |
| 2. Retrieval and tools | Give the model your documents and systems at run time | Facts that change, private data | An index, access control on documents, freshness |
| 3. Fine-tune (often LoRA) | Train small adapter weights on your examples | Fixed formats, tone, a narrow task, a smaller and cheaper model | Labelled data, training runs, a new model to evaluate and version |
| 4. Distil | Train a small model on a large model's answers | High volume, latency budgets, self-hosting | All of rung 3, plus the large model's licence terms for its outputs |
| 5. Continued pre-training | More training on a large corpus from your domain | A language or domain the model barely knows | Many GPUs and a data pipeline |
| 6. Pre-train from scratch | Your own model | Almost never for an enterprise agent team | A research lab's budget |

For Brightly Bank, rung 1 and 2 serve most turns through Claude. The self-hosted model that handles card
data is an open-weight instruction model, possibly with a LoRA adapter for the bank's dispute forms (rung 3).
vLLM can serve LoRA adapters next to the base model, so one deployment can host several adapters.

## 2. Choosing an open-weight model

Check, in this order:

1. **Licence.** Some open-weight models use permissive licences such as Apache 2.0; others carry use
   restrictions, user-count thresholds or naming rules. Your legal team reads the licence, not a summary.
2. **Your evals.** Run your golden set and safety suite on the candidates. Public leaderboards are a
   shortlist, not a decision.
3. **Size and memory.** Weights take roughly (parameters x bytes per parameter): an 8-billion-parameter
   model in 16-bit precision needs about 16 GB for weights alone, before the KV cache. Quantising to 8-bit
   (for example FP8) roughly halves that, 4-bit (AWQ, GPTQ, GGUF for llama.cpp and Ollama) roughly quarters
   it. Every quantised variant is a new model: run the evals again.
4. **Context length you really need.** Longer maximum context means more KV cache per request and fewer
   requests at once (stage 4).
5. **Serving support.** Is the architecture supported by the serving engine version you pin? Our sandbox
   met exactly this problem (stage 4).
6. **Provenance.** Who published it, which exact revision, with which checksums.

## 3. The supply chain from weights to pod

```mermaid
flowchart LR
    HUB[Model hub<br/>exact revision] -->|download once,<br/>check hashes| MIRROR[(Internal model<br/>registry or bucket)]
    MIRROR --> SCAN[Scan: licence, format,<br/>safetensors only]
    SCAN --> EVAL[Evals: golden,<br/>safety, injection]
    EVAL --> BUILD[Build image<br/>vLLM pinned + weights]
    BUILD --> SIGN[SBOM, signature,<br/>provenance]
    SIGN --> REG[(Container registry<br/>by digest)]
    REG --> PRE[Preprod] --> PROD[Production]
    ADM{{Admission policy:<br/>signed images only}} -.-> PRE & PROD
```

Rules that keep it trustworthy (OWASP Agentic ASI04, supply chain; OWASP LLM03 in the LLM list):

- **Pin the exact revision** of the model, not a branch name. Record it in the model card.
- **Mirror it.** Download once into your own registry or bucket; production never talks to a public hub
  (`HF_HUB_OFFLINE=1` in the [Kubernetes deployment](../deploy/k8s/deployment.yaml)).
- **Safetensors only.** Older pickle-based weight files (`.bin`, `.pt`) can run code when loaded. Reject
  them or convert them in an isolated job.
- **Never trust remote code by default.** Some model repositories ship Python code that runs when you
  load the model. Keep `--trust-remote-code` off unless security has reviewed that code.
- **Bake or mount read-only, by digest.** Our [`tiny-model/Dockerfile`](../deploy/tiny-model/Dockerfile)
  bakes the weights into the image; the Compose sandbox mounts them read-only. Either way, the same bytes
  run in preprod and production.
- **Sign and describe the image.** An SBOM (software bill of materials) lists what is inside; a signature
  (for example with Sigstore cosign) and build provenance show who built it from what. An admission policy
  in the cluster refuses unsigned images.
- **Scan and patch.** The serving engine is software with vulnerabilities like any other: vLLM v0.35.0
  (December 2026) included security fixes. Upgrade on purpose, with evals and a canary (stage 8).

## 4. Serving engines

| Option | Good for | Notes |
|---|---|---|
| [vLLM](https://docs.vllm.ai/) | Production serving on GPUs; CPU images for tests | OpenAI-compatible server, continuous batching, paged KV cache, Prometheus metrics. Used in this module. |
| [SGLang](https://docs.sglang.ai/) | Production serving, strong on structured and multi-call workloads | Also OpenAI-compatible. Not tested in this module. |
| [Ollama](https://ollama.com/) and llama.cpp | Laptops and edge devices, GGUF quantised models | Easy to start; not designed for high-throughput multi-tenant serving. Compose profile included, not tested here. |

Keep the agent talking to **one API shape** (the OpenAI-compatible chat API, or your gateway's API) so you
can move between engines and providers without changing agent code. The labs do exactly this.

## 5. Enterprise models

Claude is available through the Anthropic API and through cloud platforms: Amazon Bedrock, Google Cloud
Vertex AI and Microsoft Foundry. Prices, features and data terms can differ by platform; read each
platform's pages. Model IDs we checked on 2026-12-16 are in [tokenomics](tokenomics-and-inference.md).

What you still own when someone else serves the model:

- **Data terms**: retention, where data is processed, whether it is used for training. Get them in writing
  and record them in the ADR.
- **Quotas and rate limits**: tokens and requests per minute, raised before launch (stage 3 sizing).
- **Deprecations**: model versions are retired on a published schedule. Track the dates; treat a model
  change as a release (stage 8).
- **A second path**: another region, platform or model for failover (stage 7).
- **A gateway** in front of all providers for keys, quotas per team, logging, redaction and routing. Open-source
  options such as [LiteLLM](https://docs.litellm.ai/) exist; many enterprises use their API gateway. Not
  tested in this module.

## 6. The model card

Every model you serve, self-hosted or not, gets a [model card](../templates/model-card.md): what it is,
exact version, licence, what it was evaluated on and the scores, where it may be used, where it must not,
and who owns it.

## Check yourself

1. Your team wants to fine-tune because answers are too long. Which rung would you try first, and why?
2. Why is a pickle-based weight file a security risk, and what do you use instead?
3. Name three things you still own when an enterprise provider serves the model.
