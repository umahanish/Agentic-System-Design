# Google Cloud: AI services, managed and cloud-native

[Back to the guide](README.md) · [AWS](aws.md) · [Azure](azure.md) · [catalog](catalog.md)

Names and status checked on **21 December 2026**; the names were checked again on **26 December 2026**
against Google's [name-changes page](https://docs.cloud.google.com/gemini/platform/name-changes) (last
updated 23 December 2026). Google has renamed this platform twice: **Vertex AI** became **Gemini
Enterprise Agent Platform** on 22 April 2026, and that became the **Gemini platform** (or simply Gemini)
later in 2026. Google's page gives no date for the second change. Some of Google's pages, the console and
older guides still use one of the two earlier names.

| Vertex AI name | Gemini Enterprise Agent Platform name (April 2026) | Gemini platform name (now) |
|---|---|---|
| Vertex AI Platform | Gemini Enterprise Agent Platform | Gemini platform |
| Vertex AI Studio | Agent Studio | Studio |
| Vertex AI Model Garden | Model Garden | Model garden |
| Vertex AI Model Registry | Model Registry | Model registry |
| Vertex AI Agent Engine | Agent Runtime | Agent runtime |
| Vertex AI Search | Agent Search | Agent search |
| Vertex AI Vector Search | Vector Search | Vector search |
| Vertex AI Pipelines | Pipelines | Pipelines |
| Vertex AI Training | Managed Training | Managed training |
| Vertex AI Online Inference | Online Inference | Online inference |

Three things kept the old name. Code and permissions in this repository use them, so do not rename them:
the API is still `aiplatform.googleapis.com`, the IAM role is still `roles/aiplatform.user`, and the
Anthropic SDK's client is still `AnthropicVertex` (the starter agent's setting is `LLM_PROVIDER=vertex`,
[step 09](../blueprint/09-model-serving.md)).

## The services, and when to leave them

| Service | What it does | Use it when | Go cloud-native when |
|---|---|---|---|
| **Model garden** | Models as an API: Gemini, Claude and more than 200 others, plus open-weight models to deploy | The default for generative AI on Google Cloud | The model must run where no endpoint processes data, or you serve your own weights: vLLM on GKE |
| **Agent Development Kit (ADK)** | An open-source framework for agents | Any agent, managed or not: it runs in Agent runtime or in your own pods | |
| **Agent runtime, Sessions, Memory Bank** | Run agents for you, with sessions and long-term memory | A new agent and a team that would rather not run it | The agent already runs on GKE with the blueprint's zero-trust controls, or must move between clouds |
| **Agent Gateway, Agent Identity, Agent Registry** | Governed connections between agents and tools (Model Armor enforced in the gateway), an identity per agent, and a catalog of agents and tools | Many agents across teams that need one place for policy and audit | |
| **RAG Engine** | Managed RAG: ingestion, chunking, embeddings, retrieval | A standard RAG pipeline, little time | Retrieval needs custom chunking or ranking you control |
| **Vector search** | Large-scale vector search with low latency | Very large vector sets | |
| **Agent search** (formerly Vertex AI Search) | Search over company sites and documents | Search across many company sources | |
| **AlloyDB AI, Cloud SQL, BigQuery** | Vector search in the database or warehouse (pgvector in PostgreSQL) | The vectors belong next to the data they describe | |
| **Model Armor** | Screens prompts and responses: prompt injection, sensitive data, harmful content; works for any model | Default guardrail on Google Cloud ([step 10](../blueprint/10-guardrails.md)) | Data that may not leave the cluster: an open-source classifier on vLLM |
| **Agent evaluation, model tuning** | Evaluate agents and models; tune supported models | A customised model that Google still serves for you | The adapter must run on an open-weight model you control |
| **Managed training, Online inference, Model registry, Pipelines** | The ML platform for your own models | Your own weights, without a team that runs GPUs on Kubernetes | Your GPU team already runs GKE: KServe or vLLM, MLflow |
| **Document AI, Speech-to-Text, Text-to-Speech, Translation, Vision** | Prebuilt AI | A common task done well by a ready model | The API is not in the region your data must stay in |
| **GKE Inference Gateway** | Model-aware load balancing for vLLM on GKE: prefix-cache-aware routing, disaggregated serving with llm-d (GA September 2025) | You go cloud-native on GKE and want help with the model server | |
| **NVIDIA GPUs and TPUs** | Accelerators for training and inference | Tier 4 and 5 | |
| **Gemini Enterprise** (a separate product from the Gemini platform) | An agent workspace for staff over company data | Staff productivity, not customer-facing | |

## How you pay

Gemini platform models: **Standard PayGo** per token, **Priority PayGo** at a premium, **Flex PayGo** at a
discount, **Batch inference**, and **Provisioned Throughput** for reserved capacity. The endpoint you call
(regional or global) sets where requests are processed. Self-hosted: GPU or TPU VMs on demand, Spot and
committed use discounts, plus everything in lab 9's `selfhost_cost`.

## Brightly Bank on Google Cloud

Google Cloud has a region in Doha (`me-central1`, three zones), so it is Brightly's fallback when Azure GPU
quota is short ([cloud guide](../../problem-to-production/visual-journey/cloud-guide.md)). The card-data
model runs on vLLM on GKE in `me-central1`, behind GKE Inference Gateway; the redacted turns go to Claude
through the Gemini platform with Workload Identity Federation for GKE; Model Armor screens them; knowledge search
is pgvector on Cloud SQL or AlloyDB.

## Watch out for

- **Endpoint, not region.** The global endpoint has the most capacity and the weakest residency promise.
- **Two names for one thing.** Search both the old and the new name in the documentation and in the
  console while the rename settles.
- **Preview features.** Agent Gateway's cross-cloud option and several governance features were in
  preview in December 2026. Read the status label on each page.
