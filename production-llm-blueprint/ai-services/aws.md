# AWS: AI services, managed and cloud-native

[Back to the guide](README.md) · [Azure](azure.md) · [Google Cloud](gcp.md) · [catalog](catalog.md)

Names and status checked on **21 December 2026** ([sources](../sources.md#ai-services-guide)). The
blueprint's AWS root builds the cluster this page's cloud-native column runs on ([step 05](../blueprint/05-kubernetes-cluster.md)).

## The services, and when to leave them

| Service | What it does | Use it when | Go cloud-native when |
|---|---|---|---|
| **Amazon Bedrock** | Foundation models as an API: Claude, Amazon Nova, and open-weight models, billed per token or by provisioned capacity | The default for generative AI on AWS. Claude runs here on the `bedrock-mantle` endpoint ([step 09](../blueprint/09-model-serving.md)) | The model must run where Bedrock does not process data, or you serve your own weights at steady high volume: vLLM on EKS |
| **Bedrock AgentCore** | Building blocks to run agents: Runtime, Memory, Gateway (tools and MCP), Identity, Code Interpreter, Browser, Observability, Policy, Evaluations, Registry. Works with any framework and model | A new agent, and a team that would rather not run sessions, memory and a tool gateway | Your agent already runs on EKS with the blueprint's mTLS, policies and signed images, or must move between clouds |
| **Bedrock Knowledge Bases** | Managed RAG: ingestion, chunking, embeddings, a vector store, retrieval | Documents in S3, a standard RAG pipeline, little time | Retrieval needs custom chunking or ranking, or the index must live in a database you already run |
| **Amazon S3 Vectors** | Vector storage and search inside S3 (GA December 2025) | Large, cheap vector sets where a little more query latency is fine | |
| **Amazon OpenSearch Service** (and Serverless) | Search and vector search, keyword and semantic together | Hybrid search with relevance tuning | OpenSearch on EKS, if residency or cost forces it |
| **Amazon Kendra** | Enterprise search over company sources with connectors | Staff search across many company systems | |
| **Bedrock Guardrails** | Content filters, denied topics, sensitive data, grounding checks; `ApplyGuardrail` works for any model | Default guardrail on AWS ([step 10](../blueprint/10-guardrails.md)) | Data that may not leave the cluster: an open-source classifier such as Llama Guard on vLLM |
| **Bedrock model customization** | Fine-tuning, distillation and reinforcement fine-tuning of supported models | You need a customised model that Bedrock still serves for you | The adapter must run on an open-weight model you control |
| **Amazon SageMaker AI** | Training jobs, managed endpoints, HyperPod clusters, Model Registry, Pipelines, JumpStart | Your own weights, without a team that runs GPUs on Kubernetes | Your GPU team already runs EKS, or the model must move with you: KServe or vLLM on EKS, MLflow |
| **Amazon Textract, Transcribe, Polly, Translate, Comprehend, Rekognition** | Prebuilt AI for documents, speech, translation, text and images | A common task done well by a ready model | The service is not in the region your data must stay in |
| **NVIDIA GPU instances, AWS Trainium and Inferentia** | Accelerators for training and inference; Trainium and Inferentia need the Neuron SDK | Tier 4 and 5 | |
| **Amazon Quick Suite** | An AI workspace for staff over company data (October 2025; it took over QuickSight) | Staff productivity, not customer-facing | |

New at re:Invent 2026 and in preview, so not for regulated production without a risk acceptance:
**Bedrock Gateway** (central model access, spending limits and routing; gated preview) and **Claude
Managed Agents for Amazon Bedrock**. Read AWS's own page for each before you plan on it.

## How you pay

Bedrock: on-demand per token in the Standard tier, a Priority tier at a premium and a Flex tier at a
discount, batch inference at about half the on-demand price for supported models, and Provisioned
Throughput by the hour per model unit, with no term or a 1- or 6-month term. Cross-region inference has
in-region, geographic and global profiles, each with its own price and its own processing location.
Self-hosted: EC2 on-demand, Spot and Savings Plans for the GPU nodes, plus everything in lab 9's
`selfhost_cost`.

## Brightly Bank on AWS

AWS has no region in Qatar ([cloud guide](../../problem-to-production/visual-journey/cloud-guide.md)), so
the card-data model cannot run in-country on AWS: it would run in the bank's own data centre, and
everything else in `me-central-1` (UAE) or the region the ADR names. The redacted turns use Claude in
Bedrock through the pod's EKS Pod Identity; Bedrock Guardrails screens them; Knowledge search is pgvector on
Aurora PostgreSQL.

## Watch out for

- **Inference profile, not region.** A global cross-region profile may process a request outside your
  geography. Pick the profile that matches the data class.
- **Quota per model and region.** The default tokens-a-minute quota is far below what 1 million users need
  ([step 14](../blueprint/14-scaling-to-1m-users.md)).
- **AgentCore and SageMaker both run agents and models.** Pick one per job, and write which.
