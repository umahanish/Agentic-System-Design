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
- Claude on the Gemini platform (formerly Vertex AI; the SDK class keeps the old name): `AnthropicVertex(project_id, region)`, `global` region recommended, bare model ids (Anthropic SDK documentation)

## Guardrails

- [Amazon Bedrock ApplyGuardrail API](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_ApplyGuardrail.html): `source`, `content`, `action` = `NONE` or `GUARDRAIL_INTERVENED`
- [Azure AI Content Safety: Prompt Shields quickstart](https://learn.microsoft.com/en-us/azure/ai-services/content-safety/quickstart-jailbreak): `text:shieldPrompt`, `api-version=2024-09-01`, `userPrompt`, `documents`, `attackDetected`
- [Model Armor: sanitize prompts and responses](https://docs.cloud.google.com/model-armor/sanitize-prompts-responses): `sanitizeUserPrompt`, `filterMatchState` = `MATCH_FOUND` or `NO_MATCH_FOUND`
- [Model Armor template resource (Pulumi registry, same schema as Terraform)](https://www.pulumi.com/registry/packages/gcp/api-docs/modelarmor/template/)

## Pipelines

- [GitHub: OpenID Connect in AWS](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)
- [GitHub: OpenID Connect in Google Cloud](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-google-cloud-platform)
- [OWASP Workload Identity Federation cheat sheet](https://cheatsheetseries.owasp.org/cheatsheets/Workload_Identity_Federation_Cheat_Sheet.html)

## AI services guide

- [Gemini platform: name changes from previous versions](https://docs.cloud.google.com/gemini/platform/name-changes) (last updated 23 December 2026; read 26 December 2026): Vertex AI to Gemini Enterprise Agent Platform to Gemini platform, with the component names; gives no date for the second change
- [Introducing Gemini Enterprise Agent Platform](https://cloud.google.com/blog/products/ai-machine-learning/introducing-gemini-enterprise-agent-platform/) (22 April 2026): "the evolution of Vertex AI"; Agent Runtime, Agent Gateway, Agent Identity, Agent Registry, Memory Bank, Model Garden, Model Armor
- [Gemini platform overview](https://docs.cloud.google.com/gemini-enterprise-agent-platform/overview): "The Gemini platform (or, simply Gemini)"; ADK, Model Garden, RAG Engine, Vector Search, Agent Runtime, Sessions, Memory Bank, Agent Registry, Agent Identity, Agent Gateway, agent evaluation
- [Gemini platform release notes](https://docs.cloud.google.com/gemini-enterprise-agent-platform/release-notes): Agent Gateway for cross-cloud in limited preview (December 2026)
- [Gemini platform consumption options](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/deploy/consumption-options): Standard, Priority and Flex PayGo, Provisioned Throughput, batch
- [GKE Inference Gateway and Quickstart are GA](https://cloud.google.com/blog/products/ai-machine-learning/gke-inference-gateway-and-quickstart-are-ga) (11 September 2025): prefix-aware routing, disaggregated serving with llm-d and vLLM
- [Vertex AI is now Gemini Enterprise Agent Platform: what changed](https://gcpstudyhub.com/blog/vertex-ai-replaced-by-gemini-enterprise-agent-platform) (third party, May 2026, before the second rename): the API is still `aiplatform.googleapis.com`
- [What is Amazon Bedrock AgentCore?](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html): Runtime, Memory, Gateway, Identity, Code Interpreter, Browser, Observability, Evaluations, Policy, Registry; any framework and model
- [Amazon Bedrock pricing](https://aws.amazon.com/bedrock/pricing/): on-demand, Priority and Flex tiers, batch (about half of on-demand), Provisioned Throughput (no term, 1 or 6 months), cross-region inference profiles
- [Amazon S3 Vectors is generally available](https://aws.amazon.com/about-aws/whats-new/2025/12/amazon-s3-vectors-generally-available) (December 2025)
- [Top announcements of AWS re:Invent 2025](https://aws.amazon.com/blogs/aws/top-announcements-of-aws-reinvent-2025): Nova 2, S3 Vectors GA, Trainium3, AgentCore evaluations and policy
- [Introducing Amazon Quick Suite](https://aws.amazon.com/about-aws/whats-new/2025/10/amazon-quick-suite-agentic-ai-powered-workspace) (October 2025)
- [AWS re:Invent 2026 highlights (InfoQ)](https://www.infoq.com/news/2026/12/aws-reinvent-2026-highlights/) (third party): Bedrock Gateway in gated preview, Claude Managed Agents for Amazon Bedrock in preview
- [Foundry Tools, rebrand from Azure AI services](https://msmessagecenter.com/AZ526132/) (third-party copy of Azure message AZ526132, November 2025)
- [Foundry Tools product page](https://azure.microsoft.com/en-us/products/ai-foundry/tools/): Document Intelligence and Content Understanding, Translator, Speech, Vision, Language; Foundry Models, Foundry Agent Service, Foundry IQ
- [What's new in Microsoft Foundry at Build 2026](https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-build-2026/): hosted agents, Foundry IQ knowledge bases GA, memory in preview
- [Foundry IQ, now managed for you in every Foundry project](https://techcommunity.microsoft.com/blog/azure-ai-foundry-blog/foundry-iq-now-managed-for-you-in-every-foundry-project/4573316) (18 November 2026): runs on Azure AI Search; limited preview
- [Foundry Models deployment types](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/concepts/deployment-types): Global, Data Zone (US, EU, APAC), Standard and Regional; standard, provisioned and batch; Developer
- [AI toolchain operator (KAITO) for AKS](https://learn.microsoft.com/azure/aks/ai-toolchain-operator): managed add-on, vLLM, OpenAI-compatible API

## What was tested, and what was not

| Part | Tested | Not tested |
|---|---|---|
| Labs, eval harness, guardrail request and response shapes, registry, dataset checks, plan gate, sizing | Unit tests and `run_all_checks.py`, offline | The guardrail adapters against live cloud APIs |
| Terraform (6 roots) | Parsed offline; `fmt`, `init -backend=false` and `validate` in CI on every pull request | `plan` or `apply` in a real account |
| Kubernetes overlays | Rendered with kustomize; blueprint rules; kubeconform with CRD schemas in CI | Applied to a real cluster; Istio ambient with the NetworkPolicies on a live cluster |
| Pipelines | Read through | Run against real accounts (they need your OIDC setup) |
| `LLM_PROVIDER` in the starter agent | Unit test of the client chosen for each provider | Calls to Bedrock, Foundry or the Gemini platform |
| Prices | None are quoted as fact; labs 1 and 9 and the sizing use illustrative numbers you replace | |
| AI services guide | Lab 9 and the catalog table, offline | Any AI service called live; preview and GA status beyond the date given |
| TLS to Prometheus (cert-manager, KEDA, Grafana, prometheus-adapter) | Certificates schema-checked; the charts rendered in CI with the TLS values | Run on a live cluster |
| Helm chart versions | Pinned in `k8s/platform/addons.yaml`; CI checks that each version exists in its official repository | Installed together on a live cluster |
