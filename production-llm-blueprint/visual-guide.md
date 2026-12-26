# Visual guide: Production LLM Blueprint

Every picture in this module, with a text equivalent. The pictures are made by
[`tools/gen_visuals.py`](tools/gen_visuals.py); the animated ones play in a browser and on GitHub.

## The sixteen steps

![The sixteen steps](assets/blueprint-journey.svg)

```mermaid
flowchart LR
    S01[01 Decide] --> S02[02 Accounts] --> S03[03 Terraform] --> S04[04 Network]
    S04 --> S05[05 Cluster] --> S06[06 Add-ons] --> S07[07 Identity] --> S08[08 Zero trust]
    S08 --> S09[09 Serving] --> S10[10 Guardrails] --> S11[11 MLOps] --> S12[12 Testing]
    S12 --> S13[13 Pipelines] --> S14[14 Scale to 1M] --> S15[15 Observe] --> S16[16 Go live]
```

## One request, end to end

![One request through every layer](assets/request-path.svg)

```mermaid
flowchart LR
    U[Customer app<br/>OIDC + PKCE] --> E[Edge<br/>WAF, DDoS, TLS] --> G[Gateway<br/>JWT, rate limit]
    G --> A[Agent pod<br/>token again, scopes, policy]
    A --> GR[Managed guardrail<br/>prompt check]
    GR --> M{Card data?}
    M -- no --> C[Claude on Bedrock,<br/>Foundry or Gemini platform]
    M -- yes --> V[vLLM in-country<br/>mTLS, agent only]
    C --> O[Output check<br/>PII mask, grounding]
    V --> O
    O --> T[Tool gateway<br/>scope, limit, approval]
    T --> L[Audit and traces<br/>every version recorded]
```

## Three pipelines, one way to production

![Three pipelines](assets/three-pipelines.svg)

```mermaid
flowchart LR
    PR[Pull request] --> CK[Checks<br/>fmt, tests, scans]
    CK --> GT[Gates<br/>plan gate, eval gate]
    GT --> RV[Review]
    RV --> AP[Apply or build<br/>SBOM, provenance]
    AP --> SG[Sign and register]
    SG --> GO[GitOps PR<br/>pin the digest]
    GO --> AR[Argo CD<br/>cluster = Git]
    AR --> CN[Canary<br/>auto rollback]
```

## How to test an LLM

![Testing the LLM](assets/testing-the-llm.svg)

| Layer | When | Gate |
|---|---|---|
| Unit and mock evals | Every commit | Must pass |
| Golden set | Every candidate | Minimum pass rate, no regression against the baseline |
| Safety and PII | Every candidate | 100% (critical) |
| LLM judge | Before a release | Only after it agrees with people |
| Load test | Before a release | p95 and error rate within the SLO at 1.5 times peak |
| Shadow, canary, online | Release and after | Written canary rules; drift checks |

## The same blueprint on three clouds

![Cloud map](assets/cloud-map.svg)

The same content as a table: [cloud-map.md](cloud-map.md).

## GPU autoscaling

![GPU autoscaling](assets/gpu-autoscaling.svg)

Lab 8, morning peak, 3-minute cold start: the largest queue for 1 to 8 warm replicas is 88, 84, 72, 52,
28, 8, 0, 0 requests, and GPU minutes paid rise from 67 to 128. With a queue limit of 10, the smallest
warm pool is 6 replicas.

## AI services: from fully managed to cloud-native

![Six tiers](assets/ai-services-spectrum.svg)

| Tier | You run | Example |
|---|---|---|
| 1. SaaS assistant | Settings and data connections | Microsoft 365 Copilot, Gemini Enterprise, Amazon Quick Suite |
| 2. Prebuilt AI APIs | The calls | Textract, Document Intelligence, Document AI |
| 3. Models and agents as a service | Prompts, tools, agent code | Bedrock, Microsoft Foundry, Gemini platform |
| 4. Managed ML platform | Your weights and training code | SageMaker AI, Azure Machine Learning, Gemini platform managed training |
| 5. Cloud-native | Open-source parts on managed Kubernetes | vLLM, KServe, Qdrant on EKS, AKS, GKE |
| 6. Your own VMs | Everything | GPU VMs or a data centre |

## Managed or cloud-native: the questions, in order

![The questions, in order](assets/ai-services-decision.svg)

```mermaid
flowchart LR
    R{Data processed<br/>where it must be?} -- no --> CN[Cloud-native or<br/>managed ML in-country]
    R -- yes --> W{Must run your<br/>own weights?}
    W -- yes --> T{GPU team?}
    T -- yes --> CN2[Cloud-native]
    T -- no --> ML[Managed ML platform]
    W -- no --> E{Cheaper option passes<br/>the same evals?}
    E -- no --> M[Managed]
    E -- yes --> C{Cheaper by more<br/>than the margin, and a GPU team?}
    C -- yes --> CN3[Cloud-native for cost]
    C -- no --> M
```

## AI services on each cloud

![AI services catalog](assets/ai-services-catalog.svg)

The same content as a table: [ai-services/catalog.md](ai-services/catalog.md).

## Where the monthly bills cross

![Break-even](assets/ai-services-break-even.svg)

Lab 9, Brightly Bank's redacted turns, illustrative prices: per-token billing grows in a straight line with
use; the self-hosted bill (53 GPU replicas, platform and on-call) is almost flat. With no prompt cache the
two cross near 4.4 million turns a month; Brightly runs about 51 million. Claude still answers these turns,
because the open-weight model fails the golden suite.

