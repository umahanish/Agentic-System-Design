# Sources and what was not tested

Checked on **21 December 2026**. Cloud services, versions, limits and regions change: check again before
you rely on one.

## Versions and platform facts

- [Amazon EKS: Kubernetes version lifecycle](https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions.html): 1.37, 1.36 and 1.35 in standard support; 1.37 until 1 December 2027
- [AKS: supported Kubernetes versions](https://learn.microsoft.com/azure/aks/supported-kubernetes-versions): 1.35 to 1.37 supported; 1.37 GA October 2026
- [GKE release channels](https://docs.cloud.google.com/kubernetes-engine/docs/concepts/release-channels)
- [terraform-aws-modules/eks: EKS Auto Mode](https://www.mintlify.com/terraform-aws-modules/terraform-aws-eks/compute/eks-auto-mode): module `~> 21.0`, `compute_config`, `kubernetes_version`
- [Terraform AzureRM provider 5.0 is generally available](https://www.hashicorp.com/blog/terraform-azurerm-provider-50-now-generally-available) (28 July 2026): no automatic resource provider registration
- [Terraform provider for Google Cloud 8.0 is generally available](https://hashicorp.com/en/blog/terraform-provider-for-google-cloud-80-now-generally-available) (22 September 2026)
- [Terraform AWS provider 6.0](https://www.hashicorp.com/blog/terraform-aws-provider-6-0-now-generally-available)

## Claude on the clouds

- [Claude in Amazon Bedrock (bedrock-mantle)](https://platform.claude.com/docs/en/build-with-claude/claude-in-amazon-bedrock): endpoint `bedrock-mantle.{region}.api.aws`, IAM action `bedrock-mantle:CreateInference`, `anthropic.` model ids, regions including `me-central-1` (global endpoint), default quota 2 million input tokens a minute
- [Claude in Microsoft Foundry](https://platform.claude.com/docs/en/build-with-claude/claude-in-microsoft-foundry): `AnthropicFoundry`, `ANTHROPIC_FOUNDRY_API_KEY` and `ANTHROPIC_FOUNDRY_RESOURCE`, Entra ID with `azure_ad_token_provider`, deployment names as model ids, Cognitive Services User role
- Claude on Vertex AI: `AnthropicVertex(project_id, region)`, `global` region recommended, bare model ids (Anthropic SDK documentation)

## Guardrails

- [Amazon Bedrock ApplyGuardrail API](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_ApplyGuardrail.html): `source`, `content`, `action` = `NONE` or `GUARDRAIL_INTERVENED`
- [Azure AI Content Safety: Prompt Shields quickstart](https://learn.microsoft.com/en-us/azure/ai-services/content-safety/quickstart-jailbreak): `text:shieldPrompt`, `api-version=2024-09-01`, `userPrompt`, `documents`, `attackDetected`
- [Model Armor: sanitize prompts and responses](https://docs.cloud.google.com/model-armor/sanitize-prompts-responses): `sanitizeUserPrompt`, `filterMatchState` = `MATCH_FOUND` or `NO_MATCH_FOUND`
- [Model Armor template resource (Pulumi registry, same schema as Terraform)](https://www.pulumi.com/registry/packages/gcp/api-docs/modelarmor/template/)

## Pipelines

- [GitHub: OpenID Connect in AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)
- [GitHub: OpenID Connect in Google Cloud](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-google-cloud-platform)
- [OWASP Workload Identity Federation cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/Workload_Identity_Federation_Cheat_Sheet.html)

## What was tested, and what was not

| Part | Tested | Not tested |
|---|---|---|
| Labs, eval harness, guardrail request and response shapes, registry, dataset checks, plan gate, sizing | Unit tests and `run_all_checks.py`, offline | The guardrail adapters against live cloud APIs |
| Terraform (6 roots) | Parsed offline; `fmt`, `init -backend=false` and `validate` in CI on every pull request | `plan` or `apply` in a real account |
| Kubernetes overlays | Rendered with kustomize; blueprint rules; kubeconform with CRD schemas in CI | Applied to a real cluster; Istio ambient with the NetworkPolicies on a live cluster |
| Pipelines | Read through | Run against real accounts (they need your OIDC setup) |
| `LLM_PROVIDER` in the starter agent | Unit test of the client chosen for each provider | Calls to Bedrock, Foundry or Vertex AI |
| Prices | None are quoted as fact; lab 1 and the sizing use illustrative numbers you replace | |
| TLS to Prometheus (cert-manager, KEDA, Grafana, prometheus-adapter) | Certificates schema-checked; the charts rendered in CI with the TLS values | Run on a live cluster |
| Helm chart versions | Pinned in `k8s/platform/addons.yaml`; CI checks that each version exists in its official repository | Installed together on a live cluster |
