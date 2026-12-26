# Step 09: Model serving

[Blueprint](../README.md) · previous: [08 Zero trust](08-zero-trust-and-supply-chain.md) · next: [10 Guardrails](10-guardrails.md)

**Goal:** the agent calls Claude through your cloud with its workload identity, and the self-hosted
open-weight model runs on vLLM on the GPU pool, behind an OpenAI-compatible API.

## Managed: Claude on your cloud

The starter agent picks its client from `LLM_PROVIDER`; each overlay sets it:

| | AWS | Azure | Google Cloud |
|---|---|---|---|
| `LLM_PROVIDER` | `bedrock` | `foundry` | `vertex` |
| Python client | `anthropic.AnthropicBedrockMantle(aws_region=...)` | `anthropic.AnthropicFoundry()` (or `azure_ad_token_provider=...` for Entra ID) | `anthropic.AnthropicVertex(project_id=..., region="global")` |
| Model id | `anthropic.claude-sonnet-5-5` | Your deployment name, by default `claude-sonnet-5-5` | `claude-sonnet-5-5` |
| Endpoint | `https://bedrock-mantle.<region>.api.aws/anthropic` | `https://<resource>.services.ai.azure.com/anthropic/` | Gemini platform (formerly Vertex AI), `global` region |
| Credentials | Pod Identity role with `bedrock-mantle:CreateInference` | Foundry key from Key Vault (starter), or Entra ID with the Cognitive Services User role | Workload identity with `roles/aiplatform.user` |
| Set up first | Model access for Claude in the Bedrock console | Deploy Claude in your Foundry resource; set `foundry_account_id` in Terraform | Enable Claude in the Gemini platform's Model garden |

Two things differ from the Claude API: the server-side refusal fallback is a Claude API feature, so the
overlays set `AGENT_USE_FALLBACKS=false`; and quotas are the cloud's. On the Bedrock `bedrock-mantle`
endpoint the default is 2 million input tokens a minute
([Claude in Amazon Bedrock](https://platform.claude.com/docs/en/build-with-claude/claude-in-amazon-bedrock));
step 14 shows why 1 million customers need far more, so ask early.

## Self-hosted: vLLM on the GPU pool

The model tier is `problem-to-production/deploy/k8s`: vLLM in three replicas spread over zones, weights
baked into a signed image deployed by digest, no outbound network, a PodDisruptionBudget, and the
GPU node selector and taint from step 05. The blueprint adds KEDA scaling on the queue
(`k8s/platform/scaling/vllm-scaledobject.yaml`) and the mTLS rule that only the agent may call it.

Why weights in the image and not downloaded at start-up: the image digest then pins the exact weights,
it is scanned and signed like any other code, and the pod needs no internet access. The cost is a large
image; pre-pull it, or use a streaming mount (GKE's Cloud Storage FUSE driver is turned on in the
Terraform) when start-up time matters more.

Card-data turns reach this tier only after the PII router decides so. The starter agent in
`implementations/` calls Claude only; adding the router from
[Problem to Production lab 5](../../problem-to-production/labs/README.md) as a route is part of the
[capstone](../capstone.md).

## One request, end to end

![One request through every layer](../assets/request-path.svg)

## Check it worked

```bash
kubectl -n agent-banking logs deploy/agent | grep -i provider      # the provider the agent started with
kubectl -n model-serving get pods -o wide                           # vLLM on GPU nodes in different zones
kubectl -n model-serving port-forward svc/vllm 8000:8000 &
python3 production-llm-blueprint/evals/run_evals.py --base-url http://127.0.0.1:8000 --model bank-selfhosted
```

## Common mistakes

- **Pointing the first-party client at a cloud endpoint with `base_url`.** Use the platform's client
  class; it signs requests with the workload's identity.
- **Downloading weights from the internet at start-up in production.** It needs egress, is slow, and the
  weights you get can change under the same name. Pin a revision, bake it, sign it.
- **Treating vLLM's API key as the security boundary.** It is one layer; mTLS identity and network policy
  are the others.

## Best-practice checklist

- [ ] Managed model called with workload identity, from the platform's client class
- [ ] Model quota (tokens a minute) asked for from the step 14 numbers
- [ ] Self-hosted weights pinned, baked, scanned, signed, deployed by digest
- [ ] vLLM spread over zones, with a disruption budget, scaling on its queue
- [ ] One API shape (OpenAI-compatible) for self-hosted models, so evals and load tests run unchanged
