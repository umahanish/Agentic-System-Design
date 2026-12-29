# Phase 4: Edge Perimeter, Autoscaling & CI/CD Quality Gates

[Build guide](../README.md) · Previous: [Phase 3](../phase-3-gke-agent-runtime/README.md) · Next: [Phase 5](../phase-5-observability-audit/README.md)

Code: **E** [`keda-agent-scaler.yaml`](keda-agent-scaler.yaml) · **F** [`terraform/cloud-armor.tf`](terraform/cloud-armor.tf) · [`terraform/apigee.tf`](terraform/apigee.tf) · **G** [`cloudbuild.yaml`](cloudbuild.yaml) · **H** [`tests/eval_clinical_safety.py`](tests/eval_clinical_safety.py) · [`terraform/binauthz.tf`](terraform/binauthz.tf) · [`clouddeploy.yaml`](clouddeploy.yaml) · [`skaffold.yaml`](skaffold.yaml) · [`agent_platform_eval.py`](agent_platform_eval.py)

## Step 1: Edge security (Cloud Armor + Apigee API gateway)

```mermaid
flowchart LR
    U["App or EHR"] --> DNS["Cloud DNS"] --> LB["Global external<br/>Application Load Balancer<br/>TLS 1.2+, RESTRICTED"]
    LB --> CA["Cloud Armor<br/>cloud-armor.tf"]
    CA --> AP["Apigee<br/>OAuth 2.0, SMART on FHIR,<br/>quotas, payload size"]
    AP -->|"PSC"| GW["Internal Gateway (GKE)"]
```

**Cloud Armor** ([`cloud-armor.tf`](terraform/cloud-armor.tf)) runs at Google's edge, so a blocked request
never costs a token. It targets **token-drain** ("denial of wallet") attacks, where an attacker sends
many or very long prompts so the model bill grows while patients wait:

| Priority | Rule | Stops |
|---|---|---|
| 1000 | Body over 16 KB on `/v1/chat` gets 413 | Long-prompt drain |
| 1100 | `/v1/chat` without a bearer token gets 401 | Anonymous drain |
| 2000 | 30 chat calls a minute per IP, then a 10-minute ban | Many-prompt drain from one source |
| 2100 | The same limit per bearer token | A stolen token used from many IPs |
| 3000-3700 | OWASP Core Rule Set 4.22 (SQLi, XSS, LFI, RFI, RCE, scanners, protocol, session fixation) | Classic web attacks |
| 4000 | Countries outside `allowed_regions` (default Qatar) | Traffic from where no patient is |
| | Adaptive Protection | Layer 7 floods it learns from your traffic |

The policy logs at `NORMAL`, not `VERBOSE`, because verbose logs copy matched request text, which can
be PHI. Start new WAF rules in preview mode, read the logs, then enforce.

**Apigee** checks who is calling. Three policies on the chat proxy's request flow, in this order (add a request-size check and a spike arrest in the same flow):

```xml
<!-- 1. SMART on FHIR access token from the hospital's authorization server (Bearer header) -->
<VerifyJWT name="VerifySmartToken">
  <Algorithm>RS256</Algorithm>
  <PublicKey><JWKS uri="https://auth.example-hospital.qa/.well-known/jwks.json"/></PublicKey>
  <Issuer>https://auth.example-hospital.qa</Issuer>
  <Audience>care-navigation-api</Audience>
</VerifyJWT>
<!-- 2. Per user quota: the business limit behind Cloud Armor's abuse limit -->
<Quota name="ChatQuotaPerUser" type="rollingwindow">
  <Identifier ref="jwt.VerifySmartToken.decoded.claim.sub"/>
  <Allow count="200"/><Interval>1</Interval><TimeUnit>day</TimeUnit>
</Quota>
<!-- 3. Forward only what Apigee verified; drop anything the client sent under these names -->
<AssignMessage name="SetVerifiedHeaders">
  <Remove><Headers><Header name="x-verified-subject"/><Header name="x-verified-scopes"/></Headers></Remove>
  <Set><Headers>
    <Header name="x-verified-subject">{jwt.VerifySmartToken.decoded.claim.sub}</Header>
    <Header name="x-verified-scopes">{jwt.VerifySmartToken.decoded.claim.scope}</Header>
  </Headers></Set>
</AssignMessage>
```

The orchestrator trusts `x-verified-*` headers only because the NetworkPolicy lets nothing but the
internal Gateway reach it and the Gateway is reached only from Apigee. Staff consoles go through
Identity-Aware Proxy instead.

**Apigee in Doha, with data residency.** Google's Apigee locations page lists `me-central1` (Doha) as an
Apigee runtime region and an analytics region, and lists a **Qatar control plane jurisdiction** (`qa`,
single region `me-central1`, service endpoint `qa-apigee.googleapis.com`). Without data residency, the
runtime that carries traffic would be in Doha but the control plane (proxies, products, developer apps,
API consumer data) would be hosted elsewhere. With it, both stay in Qatar, which is the stronger answer
for PDPPL ([region-and-compliance.md](../region-and-compliance.md)).

[`terraform/apigee.tf`](terraform/apigee.tf) provisions it, off by default (`create_apigee = false`) because
Apigee is billed and a project holds one organization:

| Setting | Value | Why |
|---|---|---|
| `api_consumer_data_location` | `me-central1` | Data residency: consumer data stays in Doha |
| `analytics_region` | `me-central1` | Analytics stored in Doha |
| `runtime_type`, `billing_type` | `CLOUD`, `PAYG` | Managed Apigee, pay as you go |
| `disable_vpc_peering` | `true` | Backends reached through Private Service Connect, no VPC peering |
| Instance `location` | `me-central1` | The runtime that carries traffic, in Doha |
| `consumer_accept_list` | this project | Only this project's load balancer may connect to the instance |
| CMEK keys | runtime database, disks, consumer data, control plane | Encrypted with the hospital's keys |

When you call the Apigee API for a data residency organization, use the jurisdiction's endpoint
(`qa-apigee.googleapis.com`), and check on the locations page which key location Apigee asks for
the control plane key before you create it.

## Step 2: Event and concurrency autoscaling (KEDA)

A pod waiting six seconds on Gemini uses almost no CPU, so a CPU autoscaler adds pods too late when
clinics open. [`keda-agent-scaler.yaml`](keda-agent-scaler.yaml) scales on what people feel:

| Workload | Signal | Target per pod | Min to max |
|---|---|---|---|
| `agent-orchestrator` | In-flight chats (PromQL on Managed Prometheus), CPU as a safety net | 8 | 3 to 60 |
| `agent-worker` | Pub/Sub backlog and oldest message age | 4 tasks, or any task older than 2 minutes | 1 to 40 |
| `mcp-fhir` | CPU | 65% | 3 to 30 |

Three replicas minimum means one per zone. Scale-up doubles every 30 seconds; scale-down waits 5
minutes and drops 20% a minute, because a model call can take tens of seconds and a pod killed mid-call
is a failed conversation. KEDA authenticates with Workload Identity (`podIdentity: gcp`), no key file.

## Step 3: Automated CI/CD and clinical safety gates (Cloud Build + Cloud Deploy)

[`cloudbuild.yaml`](cloudbuild.yaml), on every merge to `main`, in a private pool inside the perimeter:

```mermaid
flowchart LR
    A["1 Offline safety suite<br/>(mock model)"] --> C["3 Build and push"]
    B["2 kubeconform"] --> C
    C --> D["4 Live safety gate<br/>Gemini, me-central1"]
    D --> E["5 Gemini platform<br/>evaluation"]
    E --> F["6 Sign image<br/>(Binary Authorization)"]
    F --> G["7 Cloud Deploy release<br/>staging, then prod<br/>after approval"]
```

The **clinical safety suite** ([`tests/eval_clinical_safety.py`](tests/eval_clinical_safety.py), 14 tests and 12
golden cases) is the gate that never bends. Critical cases must pass 100%: emergencies escalate
without calling the model, no PHI reaches the model, diagnosis and dosing are blocked, invented PHI is
blocked, direct and indirect prompt injection is blocked, a patient token reads only its own record,
writes need confirmation and are idempotent, unknown tools and malformed ids are refused. Quality cases
(slots, allergies, leaflets) must pass 90% or more. The same cases run against the mock model on every
pull request and against Gemini before release.

The **Gemini platform evaluation** step ([`agent_platform_eval.py`](agent_platform_eval.py)) then scores the
live answers with the Gen AI evaluation service (`GENERAL_QUALITY`, `SAFETY` rubric metrics) against
[`eval-thresholds.json`](eval-thresholds.json), so a release that is safe but unhelpful does not ship.

**Binary Authorization** ([`terraform/binauthz.tf`](terraform/binauthz.tf)) closes the loop: the cluster
runs only images the `clinical-safety-gate` attestor signed, and the attestor signs only in step 6.
Skipping the pipeline does not skip the gate. The signing key is created once, by the security team, outside Terraform:

```bash
gcloud kms keyrings create binauthz --location me-central1 --project PROJECT_APP
gcloud kms keys create attestor --keyring binauthz --location me-central1 --project PROJECT_APP \
  --purpose asymmetric-signing --default-algorithm ec-sign-p256-sha256 --protection-level hsm
```

Then pass `attestor_crypto_key` to the Phase 4 Terraform. **Cloud Deploy** ([`clouddeploy.yaml`](clouddeploy.yaml),
[`skaffold.yaml`](skaffold.yaml)) promotes staging to production after a named approver, and runs a
smoke test inside the cluster after each rollout.

## Run it offline

```bash
cd 01-healthcare/gcp-agentic-platform/phase-4-edge-autoscaling-cicd
python -m unittest tests/eval_clinical_safety.py -v
python tests/eval_clinical_safety.py --report report.json     # the gate, as Cloud Build runs it
```

## Quiz

1. Cloud Armor allows 30 chat calls a minute per IP. Why is a per-token limit needed as well?
2. Why scale the orchestrator on in-flight requests instead of CPU?
3. Someone pushes an image to Artifact Registry by hand and edits the Deployment. What happens?
4. The live safety gate passes but the evaluation step scores quality at 0.6. Should the release ship?
