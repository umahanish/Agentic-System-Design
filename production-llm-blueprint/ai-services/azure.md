# Azure: AI services, managed and cloud-native

[Back to the guide](README.md) · [AWS](aws.md) · [Google Cloud](gcp.md) · [catalog](catalog.md)

Names and status checked on **21 December 2026** ([sources](../sources.md#ai-services-guide)). In
November 2025 Microsoft renamed **Azure AI Foundry** to **Microsoft Foundry** and **Azure AI services** to
**Foundry Tools**. Older pages, SDKs and resource types still use the old names; the services are the same.

## The services, and when to leave them

| Service | What it does | Use it when | Go cloud-native when |
|---|---|---|---|
| **Microsoft Foundry** | The platform for models, agents, knowledge, evaluation and governance, organised in projects | The home for generative AI on Azure | |
| **Foundry Models** | Models as an API: Azure OpenAI in Foundry Models, Claude, and other providers' and open-weight models | The default. Claude runs here with Entra ID and the Cognitive Services User role ([step 09](../blueprint/09-model-serving.md)) | The model must run where no deployment type processes data, or you serve your own weights: vLLM on AKS |
| **Foundry Agent Service** | Runs agents for you: prompt agents and hosted agents, tools, threads; memory was in preview at Build 2026 | A new agent and a team that would rather not run it | The agent already runs on AKS with the blueprint's zero-trust controls, or must move between clouds |
| **Foundry IQ** | Knowledge bases that ground agents in your documents, built on Azure AI Search. Knowledge bases GA at Build 2026; a managed, per-project option was in limited preview in November 2026 | Managed RAG for Foundry agents | Retrieval needs custom chunking or ranking you control |
| **Azure AI Search** | Search and vector search, keyword and semantic ranking together | Hybrid search with relevance tuning; the engine under Foundry IQ | |
| **Azure Cosmos DB, Azure Database for PostgreSQL** | Vector search in the operational database (pgvector in PostgreSQL) | The vectors belong next to the data they describe | |
| **Azure AI Content Safety** | Prompt Shields (direct and indirect prompt injection), harm categories, groundedness and protected material checks | Default guardrail on Azure ([step 10](../blueprint/10-guardrails.md)) | Data that may not leave the cluster: an open-source classifier on vLLM |
| **Foundry fine-tuning** | Fine-tuning of supported models, served by Foundry | A customised model that Foundry still serves for you | The adapter must run on an open-weight model you control |
| **Azure Machine Learning** | Training, managed online endpoints, registries, pipelines | Your own weights, without a team that runs GPUs on Kubernetes | Your GPU team already runs AKS: KServe or vLLM, MLflow |
| **Foundry Tools** | Prebuilt AI: Azure Document Intelligence and Content Understanding, Speech, Translator, Vision, Language | A common task done well by a ready model | The tool is not in the region your data must stay in |
| **AKS with the AI toolchain operator (KAITO)** | A managed AKS add-on that deploys open-weight models on GPU nodes with vLLM behind an OpenAI-compatible API | You go cloud-native on AKS and want help with the model server | |
| **API Management AI gateway** | One gateway for model and MCP traffic: token limits, cost per team, caching, load balancing, logging | Always, in front of every model ([guide](README.md#enterprise-rules-that-hold-on-every-cloud)) | A cloud-native gateway such as Envoy AI Gateway, if the same gateway must run on every cloud |
| **Microsoft 365 Copilot, Copilot Studio** | Assistants and agents for staff inside Microsoft 365 | Staff productivity, not customer-facing | |

## How you pay

Each Foundry Models deployment has a type, and the type sets both the price and where requests are
processed: **Global** (any Azure region), **Data Zone** (US, EU or APAC), and **Standard** or
**Regional** (one geography), each as standard (per token), provisioned (PTUs, reserved capacity) or
batch. A **Developer** type exists for evaluating fine-tuned models, with no residency promise and no SLA.
Self-hosted: GPU VMs on demand, Spot and reservations, plus everything in lab 9's `selfhost_cost`.

## Brightly Bank on Azure

Azure has a region in Qatar (Qatar Central, Doha) and the bank's staff already use Entra ID, which is why
the cloud guide makes Azure Brightly's first choice. The card-data model runs on vLLM on AKS in Qatar
Central (with KAITO if the team wants it); the redacted turns go to Claude in Microsoft Foundry through
Entra Workload ID; Prompt Shields screens them; knowledge search is pgvector on Azure Database for
PostgreSQL; API Management is the AI gateway.

## Watch out for

- **Deployment type, not region.** A Global deployment in a European region can process a request in
  another continent. Match the type to the data class.
- **Which models are in which deployment type and region.** Check for the exact model, with the date.
- **Preview features in agents.** Several Agent Service and Foundry IQ features were in preview in late
  2026. Read the status line at the top of each Microsoft Learn page.
