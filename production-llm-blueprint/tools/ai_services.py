"""Data for the AI services guide (production-llm-blueprint/ai-services/): the catalog of AI services on
each cloud with a cloud-native option beside it, the tiers from fully managed to self-run, and the
order of questions that picks a tier. tools/gen_visuals.py draws the pictures and writes the catalog
table in ai-services/catalog.md from this file: edit the data here, never the generated files.

Names checked on 21 December 2026 against each vendor's own pages (see ai-services/README.md#sources).
Google renamed Vertex AI to Gemini Enterprise Agent Platform in April 2026, and that to the Gemini platform
later in 2026 (Google's name-changes page, updated 23 December 2026). Its API is still
aiplatform.googleapis.com, and many roles, SDKs and pages still say Vertex AI.
"""

# (capability, AWS, Azure, Google Cloud, cloud-native option that runs on any of the three).
# Keep every cell short: the picture draws each one on a single line.
CATALOG = [
    ("Model APIs", "Amazon Bedrock", "Foundry Models", "Model garden", "vLLM on GPU nodes"),
    ("Claude", "Bedrock (bedrock-mantle)", "Microsoft Foundry", "Gemini platform", "Not possible: no open weights"),
    ("Agent runtime", "AgentCore Runtime", "Foundry Agent Service", "Agent runtime", "LangGraph or ADK in your pods"),
    ("Agent memory", "AgentCore Memory", "Agent Service memory", "Memory Bank", "Redis or PostgreSQL you run"),
    ("Tool gateway (MCP)", "AgentCore Gateway", "API Management AI gateway", "Agent Gateway", "Envoy AI Gateway"),
    ("RAG, end to end", "Bedrock Knowledge Bases", "Foundry IQ", "RAG Engine", "LlamaIndex + pgvector"),
    ("Enterprise search", "Amazon Kendra", "Azure AI Search", "Agent search", "OpenSearch on Kubernetes"),
    ("Vector store", "S3 Vectors, OpenSearch", "Azure AI Search, Cosmos DB", "Vector search, AlloyDB AI", "pgvector, Qdrant, Milvus"),
    ("Guardrails", "Bedrock Guardrails", "Azure AI Content Safety", "Model Armor", "NeMo Guardrails, Llama Guard"),
    ("Evaluation", "Bedrock, AgentCore Evaluations", "Foundry evaluations", "Agent evaluation", "evals/ harness, promptfoo"),
    ("Fine-tuning", "Bedrock customization", "Foundry fine-tuning", "Model tuning", "LoRA with TRL on GPU nodes"),
    ("Your own model, managed", "SageMaker AI", "Azure Machine Learning", "Managed training, inference", "KServe, Ray, Kubeflow"),
    ("Registry and pipelines", "SageMaker Model Registry", "Azure ML registries", "Model registry, Pipelines", "MLflow, Argo Workflows"),
    ("Reading documents", "Amazon Textract", "Document Intelligence", "Document AI", "Tesseract, Docling"),
    ("Speech and translation", "Transcribe, Polly, Translate", "Azure Speech, Translator", "Speech-to-Text, Translation", "Whisper on GPU nodes"),
    ("Accelerators", "NVIDIA, Trainium, Inferentia", "NVIDIA GPU VMs (NC, ND)", "NVIDIA GPUs, TPUs", "GPU node pools (step 05)"),
    ("Agent tracing", "AgentCore Observability", "Foundry tracing, App Insights", "Agent observability", "OpenTelemetry, Grafana"),
]
CATALOG_HEADER = ("Capability", "AWS (managed)", "Azure (managed)", "Google Cloud (managed)", "Cloud-native (any cloud)")


def tier(label, sub, color_key, caption):
    return {"label": label, "sub": sub, "color": color_key, "caption": caption}


# From the most managed to the least. color is a key of the repository palette C.
TIERS = [
    tier("SaaS assistant", "Copilot, Gemini\nEnterprise, Quick", "channel",
         "Buy a finished assistant for staff. Least control and least work: you configure, you do not build."),
    tier("Prebuilt AI APIs", "OCR, speech,\ntranslation", "edge",
         "Send a document or audio and get a result. No model to choose, no GPUs, billed per page or minute."),
    tier("Models + agents", "Bedrock, Foundry,\nGemini platform", "router",
         "Choose the model, pay per token. The cloud runs the GPUs and can run the agent, memory and tools too."),
    tier("Managed ML", "your weights,\ntheir platform", "data",
         "Bring weights you trained or chose. SageMaker AI, Azure ML or the Gemini platform runs training and endpoints."),
    tier("Cloud-native", "vLLM, KServe, Qdrant\non EKS, AKS, GKE", "agent",
         "Open-source parts on managed Kubernetes. Most control and portability; you run upgrades and on-call."),
    tier("Your own VMs", "GPU VMs or\nyour data centre", "obs",
         "Everything is yours, down to drivers. Only for rules that forbid the rest, or very steady, very high use."),
]

DECISION = [
    tier("Residency", "where must the\ndata be processed?", "guard",
         "A legal fact first. If the managed service does not process data where it must stay, it is out for that data."),
    tier("Model", "is the model you\nneed offered there?", "router",
         "Check the model, the region and the deployment type (global, data zone, regional), with the date."),
    tier("Weights", "must you run your\nown weights?", "data",
         "A fine-tuned adapter or a chosen open-weight model needs a home: a managed ML platform or your cluster."),
    tier("Eval gate", "does the cheaper\noption pass?", "ok",
         "Compare cost only between options that pass the same golden, safety and PII suites (step 12)."),
    tier("Money", "tokens against\nGPUs + people", "tool",
         "Per-token bills against GPU hours, the platform and on-call. Lab 9 finds where the two cross."),
    tier("Team", "who answers the\npager at 3 a.m.?", "human",
         "Cloud-native needs people who run GPUs, upgrades and incidents. No such team: stay managed."),
    tier("Record", "one ADR line\nper component", "obs",
         "Tier, reason, the fact that would change it, and the way out. Review it when prices or models change."),
]
