# Healthcare Agentic AI on Google Cloud (Doha): Build Guide

This guide builds the **GCP Healthcare & Agentic AI Architecture (1M users, me-central1 Doha)** in six
phases, from an empty organization to a running, audited, recoverable platform. Every phase has a
guide, the code for that phase, and a check students can run on their own laptop with no Google Cloud
account and no cost.

**Part of:** [01. Healthcare](../README.md) · **Labs:** [LAB.md](LAB.md) (optional live lab: [live-lab](live-lab/README.md)) · **Region and compliance:** [region-and-compliance.md](region-and-compliance.md) · **Threat model:** [threat-model.md](threat-model.md) · **Sources:** [sources.md](sources.md)

All patients, numbers and clinicians in this folder are fictional.

## The six phases

| Phase | Steps | Code |
|---|---|---|
| [Phase 1: Day 0 Landing Zone, Networking & Encryption](phase-1-landing-zone/README.md) | 1. Create dedicated folder and project hierarchy<br>2. Provision 3-tier Shared VPC and Private Service Connect<br>3. Configure customer-managed encryption keys (CMEK) and VPC Service Controls | **A** [`main.tf`](phase-1-landing-zone/terraform/main.tf) |
| [Phase 2: Managed PHI Data Stores & Interoperability Layer](phase-2-phi-data-stores/README.md) | 1. Cloud Healthcare API (FHIR R4 store)<br>2. Cloud SQL for PostgreSQL (agent long-term memory and transactional state)<br>3. Memorystore for Redis (ephemeral session and DLP token map)<br>4. Cloud Storage (DICOM imaging and clinical documents) | **A** [`main.tf`](phase-1-landing-zone/terraform/main.tf), Phase 2 section |
| [Phase 3: Multi-AZ GKE Cluster & Agentic Runtime Deployment](phase-3-gke-agent-runtime/README.md) | 1. Provision regional GKE cluster<br>2. Enforce namespace isolation and zero-trust NetworkPolicies<br>3. Deploy runtime PHI redaction and MCP tool loop | **B** [`k8s-agents.yaml`](phase-3-gke-agent-runtime/k8s-agents.yaml)<br>**C** [`mcp_fhir_server.py`](phase-3-gke-agent-runtime/mcp_fhir_server.py)<br>**D** [`agent_orchestrator.py`](phase-3-gke-agent-runtime/agent_orchestrator.py) |
| [Phase 4: Edge Perimeter, Autoscaling & CI/CD Quality Gates](phase-4-edge-autoscaling-cicd/README.md) | 1. Edge security (Cloud Armor + Apigee API gateway)<br>2. Event and concurrency autoscaling (KEDA)<br>3. Automated CI/CD and clinical safety gates (Cloud Build + Cloud Deploy) | **E** [`keda-agent-scaler.yaml`](phase-4-edge-autoscaling-cicd/keda-agent-scaler.yaml)<br>**F** [`cloud-armor.tf`](phase-4-edge-autoscaling-cicd/terraform/cloud-armor.tf)<br>**G** [`cloudbuild.yaml`](phase-4-edge-autoscaling-cicd/cloudbuild.yaml)<br>**H** [`tests/eval_clinical_safety.py`](phase-4-edge-autoscaling-cicd/tests/eval_clinical_safety.py) |
| [Phase 5: PHI-Safe Observability & Audit Logging](phase-5-observability-audit/README.md) | 1. OpenTelemetry Collector redaction pipeline<br>2. Immutable compliance audit vault<br>3. On-call SLO alert policies (Cloud Monitoring) | **I** [`otel-collector-config.yaml`](phase-5-observability-audit/otel-collector-config.yaml)<br>[`audit-vault.tf`](phase-5-observability-audit/terraform/audit-vault.tf), [`slo-alerts.tf`](phase-5-observability-audit/terraform/slo-alerts.tf) |
| [Phase 6: Complete Disaster Recovery & Failover Runbook](phase-6-disaster-recovery/README.md) | Recovery targets, zone loss, region loss, data restore, failback, drills | Runbook |

## One request through the platform

```mermaid
flowchart LR
    U["Patient or clinician<br/>web, mobile, EHR"] --> CA["Cloud Armor<br/>WAF, rate limits,<br/>token-drain rules"]
    CA --> AP["Apigee<br/>OAuth 2.0 and<br/>SMART on FHIR"]
    AP --> GW["Internal Gateway<br/>(GKE, private)"]
    GW --> OR["Agent orchestrator<br/>red flags, injection check,<br/>de-identify"]
    OR <--> TM[("Memorystore<br/>token map")]
    OR <-->|"tokens only"| GM["Gemini on the<br/>Gemini platform<br/>me-central1"]
    OR -->|"MCP"| MCP["MCP FHIR server<br/>isolated namespace"]
    MCP --> FHIR[("Cloud Healthcare API<br/>FHIR R4")]
    OR --> SQL[("Cloud SQL<br/>agent state")]
    OR -.-> OT["OTel Collector<br/>PHI scrubbed"] -.-> OBS["Cloud Logging, Trace,<br/>Managed Prometheus"]
```

The model never sees a name, Qatar ID, medical record number, phone number, email or date: the
orchestrator swaps each for a token like `[NAME_1]`, keeps the map in Memorystore for 15 minutes, and
swaps the tokens back only in the reply to the signed-in person. Try it offline in [Lab 4](LAB.md).

## The diagram's components, phase by phase

| Diagram box | Built in | How |
|---|---|---|
| 1M patients and clinicians (mobile, web, EHR) | Phase 4 | Apigee products and SMART on FHIR app registrations |
| Cloud DNS and Cloud CDN | Phase 4 | Public zone for the API host; CDN only for static web assets, never for API responses |
| Cloud Armor (WAF and DDoS) | Phase 4 | **F** `cloud-armor.tf` |
| Identity-Aware Proxy and TLS 1.3 termination | Phase 4 | IAP for staff consoles; TLS on the external Application Load Balancer with a `RESTRICTED` SSL policy |
| Cloud Load Balancing (external HTTPS ALB) | Phase 4 | Global external ALB with a PSC backend to Apigee |
| Apigee API gateway (OAuth2 and SMART on FHIR) | Phase 4 | Proxy policies in the Phase 4 guide |
| Cloud NAT and bastion host | Phase 1 | Cloud NAT for the app tier only; **no bastion**: IAP TCP forwarding and an org policy that forbids external IPs |
| Google Cloud VPC, subnets in me-central1-a, b, c | Phase 1 | **A** Shared VPC with edge, app and PHI data tiers |
| GKE cluster | Phase 3 | **A** regional cluster, private nodes and private control plane |
| Agent orchestrator pods (LangGraph / ADK) | Phase 3 | **D** `agent_orchestrator.py` (a plain loop, so students see every step; LangGraph or ADK fit in the same place) |
| PHI redaction and guardrail proxy | Phase 3 | **D** de-identify, red flags, injection and output checks; Sensitive Data Protection template in **A** |
| MCP tool servers (FHIR lookup, appointment scheduling, clinical RAG) | Phase 3 | **C** `mcp_fhir_server.py`, isolated by **B** |
| Web and mobile BFF services | Phase 3 | The orchestrator's HTTP API stands in; a real BFF adds per-channel shaping |
| Vertex AI (Gemini 1.5 Pro / Flash) | Phase 3 | Now the **Gemini platform** with current Gemini models (see below) |
| Vertex AI Vector Search (clinical knowledge base) | Phase 3 | Now "Vector search in Gemini": clinical RAG tool; offline keyword version in **C** |
| Short-term session memory (Memorystore for Redis) | Phase 2 | **A** `google_redis_instance.session` |
| Event broker (Pub/Sub and Kafka bridge) | Phases 2 and 4 | Pub/Sub topics in **A**; the Kafka bridge is out of scope here |
| FHIR interoperability (Cloud Healthcare API FHIR R4) | Phase 2 | **A** `google_healthcare_fhir_store.r4` |
| Cloud SQL for PostgreSQL primary and read replicas (b, c) | Phase 2 | **A** regional HA primary plus two zonal read replicas |
| Cloud Storage (CMEK encrypted DICOM and medical records) | Phase 2 | **A** two CMEK buckets with access logging |
| Cloud Healthcare API FHIR data store | Phase 2 | **A**, in the PHI data project |
| Cloud Interconnect or partner VPN, hospital EHR and labs | Phase 1 | **A** HA VPN created when peer IPs are set; Interconnect for production volumes |
| Cloud KMS (CMEK) | Phase 1 | **A** one key per service, 90-day rotation |
| Cloud Audit Logs (immutable PHI access trail) | Phase 5 | `audit-vault.tf` |
| Secret Manager and IAM roles | Phases 1 and 3 | Regional secret with CMEK; one Google service account per workload |
| Security Command Center (SIEM) | Phase 5 | Turned on at the organization; the audit vault feeds it |
| Secondary DR region, warm standby, RPO under 5 minutes | Phase 6 | Runbook; Qatar has one Google Cloud region, so read the residency section first |

## What changed from the diagram

The diagram is a good target. A few labels are out of date or promise more than an architecture can:

1. **Vertex AI is now the Gemini platform.** Google renamed Vertex AI to Gemini Enterprise Agent Platform on
   April 22, 2026, then renamed it again to the **Gemini platform** (Google's name-changes page, updated
   December 8, 2026). Terraform resources (`google_vertex_ai_*`), IAM roles (`roles/aiplatform.user`) and the
   `aiplatform.googleapis.com` API keep their old names, so the code does not change with the brand.
2. **Gemini 1.5 Pro and Flash are retired** (September 2025). This build uses `gemini-3.8-flash` for routine
   turns, `gemini-4-argon` for the hardest ones and `gemini-3.5-flash-lite` for simple classification. All
   three are stable model ids on Google's Gemini models page and generally available on the Gemini platform's
   model versions page (checked December 29, 2026). "Argon" is the public name of Google's flagship model
   since October 13, 2026, not a codename. All three are listed for the Middle East region group that
   includes Doha. Check the model versions page before each class: ids change and retire.
3. **Agent runtime (the managed agent host) is not offered in me-central1**, so the orchestrator runs on
   GKE, as the diagram already shows.
4. **"Public subnets (3 availability zones)":** on Google Cloud the external load balancer and Cloud Armor
   are global and need no subnet, and the three zones are `me-central1-a`, `-b` and `-c`. The edge tier
   here is a private subnet for the Apigee connection, and no VM has a public IP.
5. **"Air-gapped":** the PHI subnet has no internet route, no NAT and a deny-all egress firewall, and Google
   APIs are reached only through Private Service Connect inside a VPC Service Controls perimeter. That is
   strong isolation, but it is not a physical air gap, so the guide does not call it one.
6. **Bastion host:** replaced by Identity-Aware Proxy TCP forwarding. An organization policy blocks
   external IPs on every VM in the folder.
7. **"HIPAA & PHI compliant":** an architecture can support compliance but cannot be compliant on its own.
   What HIPAA and Qatar's PDPPL each mean for a Doha hospital is in [region-and-compliance.md](region-and-compliance.md).
8. **Apigee in Doha: confirmed.** Google's Apigee locations page lists `me-central1` as a runtime region and an
   analytics region, and offers a Qatar data residency jurisdiction (`qa`) whose control plane is also in
   `me-central1`. Phase 4 now provisions Apigee that way ([`apigee.tf`](phase-4-edge-autoscaling-cicd/terraform/apigee.tf)).
9. **Secondary DR region:** Qatar has one Google Cloud region, so a second region means health data
   leaves the country. Phase 6 explains the in-country and cross-border options.

## Run every check

```bash
python 01-healthcare/gcp-agentic-platform/run_all_checks.py
```

It needs Python and PyYAML (`pip install pyyaml`). It runs the clinical safety suite, the orchestrator
and MCP demos, the Terraform and Kubernetes security rules, the OTel collector pipeline rules, the
Cloud Build gate order and the links. Add `--tools` to also run `terraform validate`, `kubeconform`
and `otelcol-contrib validate` when they are on your PATH (they download providers and schemas).
GitHub Actions runs all of them on every pull request ([healthcare-gcp-checks.yml](../../.github/workflows/healthcare-gcp-checks.yml)).

Nothing here needs a live deployment. To try it on real Google Cloud cheaply, use the optional
[live lab](live-lab/README.md): a CMEK FHIR store in your own sandbox project, then teardown. If you do
apply the full Phase 1, the Terraform creates billable resources
(Cloud SQL Enterprise Plus, HA Redis, a regional GKE cluster): use `environment = "nonprod"` and the
teardown notes in each phase.
