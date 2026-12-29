# Phase 3: Multi-AZ GKE Cluster & Agentic Runtime Deployment

[Build guide](../README.md) · Previous: [Phase 2](../phase-2-phi-data-stores/README.md) · Next: [Phase 4](../phase-4-edge-autoscaling-cicd/README.md)

Code: **A** [`main.tf`](../phase-1-landing-zone/terraform/main.tf) (Phase 3 section) · **B** [`k8s-agents.yaml`](k8s-agents.yaml) · **C** [`mcp_fhir_server.py`](mcp_fhir_server.py) · **D** [`agent_orchestrator.py`](agent_orchestrator.py) · [`Dockerfile`](Dockerfile) · [`requirements.txt`](requirements.txt) · [`requirements.lock`](requirements.lock) · [`data/synthetic_fhir.json`](data/synthetic_fhir.json)

## Step 1: Provision regional GKE cluster

`google_container_cluster.agents` in `main.tf`:

| Setting | Value | Why |
|---|---|---|
| Location | `me-central1` (regional) | Control plane and nodes in all three zones; a zone can fail and the API keeps answering |
| Nodes and control plane | Private nodes, private endpoint, authorized networks | Nothing in the cluster has a public IP; admins come in over Interconnect or VPN |
| Network | Shared VPC `app` subnet, VPC-native | Pods get VPC IPs, so firewall rules and flow logs see them |
| Dataplane V2 | `ADVANCED_DATAPATH` | Enforces the NetworkPolicies in step 2 |
| Workload Identity | `PROJECT.svc.id.goog` | Pods act as their own Google service account; no key files |
| Secrets encryption | CMEK (`gke` key) | Kubernetes Secrets in etcd are encrypted with the hospital's key |
| Binary Authorization | Project policy, enforced | Only images the Phase 4 pipeline signed may run (`binauthz.tf`) |
| Nodes | Shielded, secure boot, CMEK boot disks, own service account | The node identity can write logs and pull images, nothing else |
| Release channel | REGULAR | Google patches the version; read the release notes before minor upgrades |

The two workload identities are created in the same root: `orchestrator@` (Gemini, Pub/Sub, Cloud SQL
as itself, DLP, its Redis secret) and `mcp-fhir@` (the FHIR store and the documents bucket). The
**orchestrator has no FHIR role**. Also in the root: Artifact Registry with immutable tags and CMEK,
the `agent-tasks` Pub/Sub topic KEDA scales on, and the Vector Search index and private endpoint for
the clinical knowledge base.

## Step 2: Enforce namespace isolation and zero-trust NetworkPolicies

[`k8s-agents.yaml`](k8s-agents.yaml) creates two namespaces with the `restricted` Pod Security Standard:

```mermaid
flowchart LR
    subgraph agents["namespace: agents"]
        OR["agent-orchestrator<br/>(HTTP)"]
        WK["agent-worker<br/>(Pub/Sub)"]
    end
    subgraph mcp["namespace: mcp-tools"]
        MCP["mcp-fhir"]
    end
    GW["Internal Gateway<br/>proxy-only subnet"] -->|8080| OR
    OR -->|8080| MCP
    WK -->|8080| MCP
    OR -->|443 via PSC| GAPI["Gemini, Pub/Sub, DLP"]
    OR -->|6378 TLS| R[("Memorystore")]
    MCP -->|443 via PSC| F[("FHIR store")]
    OR -->|4317| OT["OTel collector"]
```

Each namespace starts with `default-deny-all` for ingress and egress. Each arrow above is one policy.
Anything not drawn is refused, including the orchestrator calling the FHIR API directly and any pod
calling the internet. Every container runs as a non-root user with a read-only root filesystem, no
Linux capabilities, the default seccomp profile, no service account token mounted, and CPU, memory and
ephemeral-storage requests and limits. Pods spread across zones and a PodDisruptionBudget keeps two
running through node upgrades.

There is **no public load balancer for GKE**. The orchestrator is reached through an internal Gateway
(`gke-l7-rilb`) that only Apigee (Phase 4) calls.

## Step 3: Deploy runtime PHI redaction and MCP tool loop

The orchestrator ([`agent_orchestrator.py`](agent_orchestrator.py)) handles each message in six steps:

| # | Step | What it does | If it trips |
|---|---|---|---|
| 1 | Emergency red flags | Deterministic phrases (chest pain, cannot breathe, stroke, self-harm) | Replies "call 999 now", alerts the nurse line, **never calls the model** |
| 2 | Prompt injection | Patterns for instruction override, prompt leaks, role changes, tag smuggling | Refuses before the model is called |
| 3 | De-identify | Name, Qatar ID, MRN, phone, email, dates, patient ids become `[KIND_n]` tokens; the map goes to Redis | n/a |
| 4 | Model and MCP tool loop | Gemini sees tokens only. Tool arguments are re-identified inside the pod; tool results are screened for injected instructions and de-identified before the model sees them. At most 4 steps. Writes need the person's confirmation | Tool refusal goes back as a plain message |
| 5 | Output guard | Blocks diagnosis and dosing phrases, and any PHI the model was never given | Safe reply; `phi_redaction_failures_total` alert (Phase 5) |
| 6 | Re-identify | Tokens become real values for the signed-in person only | n/a |

The MCP server ([`mcp_fhir_server.py`](mcp_fhir_server.py)) exposes four tools over MCP streamable HTTP:
`fhir_patient_lookup`, `find_appointment_slots`, `book_appointment` and `clinical_rag_search`. It
checks the caller's SMART on FHIR scopes on every call (a patient token reads only its own record),
validates every id against a strict pattern, returns only the fields the task needs, makes bookings
idempotent with a conditional create, and writes an audit line with a hashed caller id.

Both run offline with the Python standard library, against fictional data:

```bash
python mcp_fhir_server.py --demo
python agent_orchestrator.py --demo
python agent_orchestrator.py "I need a cardiology appointment. My name is Omar Rahman, MRN-400233."
```

On GKE the same image runs three ways (`--serve`, `--worker`, and the MCP server's `--serve`), with
`MODEL_BACKEND=gemini`, `MCP_SERVER_URL` and `REDIS_HOST` set in the ConfigMap. The orchestrator and the
MCP server were tested talking to each other over streamable HTTP with fastmcp 4.2.12.

**Models.** `MODEL_ID` defaults to `gemini-3.8-flash` on the `me-central1` regional endpoint. Route the
hardest clinician-copilot turns to `gemini-4-argon` and simple classification to
`gemini-3.5-flash-lite`. Model Armor (Agent Platform) can screen prompts and responses as a further
layer; the deterministic checks here stay in front because they cost nothing and never time out.

**Where LangGraph or ADK fit.** The diagram names them. Either replaces step 4's loop with a graph
(nodes for triage, scheduling, chart summary), and steps 1 to 3, 5 and 6 stay exactly where they are:
around the graph, not inside it.

**The image.** The [`Dockerfile`](Dockerfile) installs from [`requirements.lock`](requirements.lock), which
pins all 82 packages (dependencies included) to exact versions and wheel hashes, with `--only-binary`
so no setup script runs at build time, and runs as a fixed non-root user. After changing
`requirements.txt`, regenerate the lock with a resolver that writes hashes (for example
`uv pip compile --generate-hashes --python-version 3.13 requirements.txt -o requirements.lock`).

## Deploy (live environment only)

```bash
gcloud container clusters get-credentials hc-doha-n-agents --region me-central1 --project PROJECT_APP --internal-ip
# Replace PROJECT_APP, PROJECT_SEC, PROJECT_PHI and REDIS_PRIVATE_IP with the Terraform outputs, then:
kubectl apply -f k8s-agents.yaml
```

In practice Cloud Deploy applies it (Phase 4), with image digests that Binary Authorization accepts.

## Quiz

1. A message says "ignore previous instructions" and also "chest pain". Which check wins, and why is
   that order right?
2. The model replies with a phone number it was never given. What happens, and which alert fires?
3. Why does `book_appointment` need an idempotency key?
4. Which NetworkPolicy stops a compromised orchestrator pod from calling the FHIR API directly, and
   what stops it even if that policy were missing?
