# 05. Insurance: Claims (FNOL), Coverage and Underwriting

**Files in this scenario:** README (this file) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · [Visual guide](visual-guide.md) · [Production readiness](production-readiness.md) · [Starter code](../implementations/domains/insurance/README.md) · [Step-by-step agent demo](../agent-demos/insurance-agent-demo/README.md)

![Insurance request flow, animated step by step](../assets/insurance-flow.svg)

*The animation follows one request through the system. The [visual guide](visual-guide.md) has more pictures: mind map, user journey, state machine, risk chart and a guardrail decision tree.*

## 1. Business context

A property and casualty insurer (home and auto, plus small commercial lines) with 6 million policies. After a hurricane or hailstorm, first notice of loss (FNOL) volume jumps 15x within hours, and adjusters are overwhelmed. The insurer wants agents that make claims intake fast and consistent, and copilots that make adjusters and underwriters more productive, while keeping coverage and payment decisions with licensed people.

| Use case | Users | What the agent does | What the agent must never do |
|---|---|---|---|
| **FNOL intake** | Policyholders | Collects what happened, photos, documents, injuries, third parties; creates the claim; sets expectations; arranges emergency services (water mitigation, towing) | Deny a claim, state coverage as final, pressure the customer |
| **Claim status and documents** | Policyholders | Status, next steps, document uploads, payment status | Reveal reserves, fraud flags or internal notes |
| **Adjuster copilot** | Claims adjusters | Summarizes the file, checks coverage against policy wording with citations, estimates from photos (advisory), drafts letters | Make the coverage decision or send denials without the adjuster |
| **Underwriting assistant** | Commercial underwriters | Ingests broker submissions (emails, schedules, loss runs), extracts data, checks appetite and guidelines, drafts referral notes | Bind coverage or set the final price |

## 2. Why an agent (and where not)

| Task | Pattern | Reason |
|---|---|---|
| "How do I file a claim?" | Semantic cache | Static |
| FNOL conversation | Agent with structured slot-filling + tools | Free-form story into a structured claim, with follow-up questions |
| Photo damage triage | Vision model, advisory output | Speeds routing; adjuster confirms |
| Coverage check | Agent + RAG over the **specific policy form and endorsements** | Must cite exact clauses; human decides |
| Fraud scoring | **Statistical model + rules** | Explainable, validated, bias-tested; the LLM only summarizes signals |
| Submission ingestion | Batch + extraction pipeline | High volume documents, offline |

## 3. Prototype to production journey

| Stage | What was built | Key lesson |
|---|---|---|
| **0 Prototype** | FNOL chat on a policy-admin sandbox; tools for policy lookup and claim creation | Agent asked too many questions; switched to a slot-based checklist that adapts by loss type |
| **1 Pilot** | Auto glass and minor water claims in one state; adjuster copilot for 30 adjusters | Coverage answers needed exact policy-form versions and endorsements; generic policy text caused errors |
| **2 Production v1** | All personal lines; coverage RAG keyed by policy form and edition; decision letters drafted for adjusters; fairness testing; regulator-ready audit | Clear rule: the agent never says "not covered"; it says "an adjuster will confirm coverage" and explains next steps |
| **3 Scale** | 1M requests/day; catastrophe surges 15x; async document processing; underwriting assistant | CAT events need queue-based intake with honest timelines and proactive outreach to policyholders in the storm path |

## 4. High-level design

```mermaid
flowchart TB
    subgraph CH["Channels"]
        APP["Mobile app and web<br/>photo and video upload"]
        PHONE["Phone and IVR"]
        AGENTPORTAL["Agent and broker portal"]
        ADJ["Adjuster workbench"]
        UW["Underwriter workbench"]
    end

    subgraph EDGE["Edge"]
        GW["API gateway<br/>policyholder login, broker SSO,<br/>staff SSO, upload scanning"]
        WR["Admission control<br/>CAT mode"]
    end

    subgraph SAFE["Safety and efficiency"]
        IG["Input guardrails<br/>PII and health data tagging,<br/>injection check on text and documents"]
        SC["Semantic cache<br/>how to file, documents needed,<br/>CAT event guidance"]
        RT["Router"]
    end

    subgraph AGENTS["Agent core"]
        FNOL["FNOL intake agent"]
        STAT["Claim status agent"]
        ACOP["Adjuster copilot"]
        UWA["Underwriting assistant"]
        DOC["Document and vision<br/>processing workers (async)"]
    end

    subgraph DET["Deterministic and statistical engines"]
        TRIAGE["Claim triage rules<br/>severity, routing, assignment"]
        FRAUD["Fraud scoring model<br/>validated, explainable"]
        EST["Estimating platform<br/>line-item pricing"]
        APPETITE["Underwriting rules<br/>appetite, authority limits"]
    end

    subgraph TOOLS["Tool layer: MCP behind tool gateway"]
        POL["Policy admin MCP<br/>policy, form, endorsements"]
        CLM["Claims MCP<br/>create, update, notes"]
        DOCS["Document MCP<br/>upload, classify, extract"]
        VEND["Vendor dispatch MCP<br/>towing, mitigation, rental"]
        PAYC["Claim payments MCP<br/>adjuster-approved only"]
        LETTER["Correspondence MCP<br/>drafts for adjuster approval"]
        HITL["Approval service<br/>adjuster, supervisor,<br/>underwriter authority"]
    end

    subgraph DATA["Systems of record"]
        PAS[("Policy administration")]
        CMS[("Claims system")]
        DMS[("Document store")]
        CDC["CDC and CAT event feeds<br/>weather, geospatial"]
        AUD[("Audit and decision log")]
    end

    MGW["Model gateway"]
    RAG["RAG: policy forms by edition,<br/>claims guidelines, state rules"]

    APP & PHONE & AGENTPORTAL --> GW
    ADJ & UW --> GW
    GW --> WR --> IG --> SC
    SC -- "miss" --> RT --> FNOL & STAT & ACOP & UWA
    FNOL --> POL & CLM & DOCS & VEND
    FNOL --> TRIAGE
    STAT --> CLM
    ACOP --> POL & CLM & DOCS & LETTER & PAYC
    ACOP --> FRAUD & EST
    UWA --> DOCS & APPETITE
    DOCS --> DOC
    ACOP & UWA --> HITL
    PAYC --> HITL
    POL --> PAS
    CLM --> CMS
    DOCS --> DMS
    CDC --> SC
    CDC --> FNOL
    AGENTS <--> MGW
    AGENTS <--> RAG
    TOOLS --> AUD
```

### Components unique to insurance

| Component | Why it exists |
|---|---|
| Policy-form-aware RAG | Coverage depends on the exact form, edition, state amendments and endorsements on that policy |
| Claim triage rules | Severity, assignment and service levels must be consistent and auditable |
| Fraud scoring model | Statistical model with validation and bias testing; the LLM never decides fraud |
| Estimating platform | Line-item repair pricing; the vision model only pre-fills damage observations |
| Correspondence drafts | Coverage and denial letters have regulated content and timelines; adjusters approve every one |
| CAT event feeds | Storm paths and declared catastrophe areas drive proactive outreach and admission control |

## 5. Main request flow: FNOL for storm damage

```mermaid
sequenceDiagram
    autonumber
    actor PH as Policyholder
    participant FN as FNOL agent
    participant POL as Policy MCP
    participant DOC as Document MCP
    participant TR as Triage rules
    participant CLM as Claims MCP
    participant VEN as Vendor MCP

    PH->>FN: "A tree fell on my roof last night, water is coming in"
    FN->>POL: get_policy(policyholder) - active, property address, deductibles
    FN-->>PH: safety first: is everyone safe? any electrical hazard?
    PH->>FN: everyone safe, water in bedroom
    FN-->>PH: asks for photos, time of loss, rooms affected
    PH->>DOC: uploads 6 photos
    DOC-->>FN: vision observations (advisory): roof breach, interior water damage
    FN->>TR: triage(loss_type=wind/tree, water_intrusion=true, habitable=yes)
    TR-->>FN: severity=medium-high, route=property CAT team, mitigation=recommended
    FN->>CLM: create_claim(structured FNOL) [policyholder confirms summary]
    CLM-->>FN: claim number
    FN->>VEN: offer_mitigation_vendor(claim, address)
    FN-->>PH: claim number, next steps, mitigation vendor booking option,<br/>"an adjuster will confirm coverage", expected contact time
```

## 6. Adjuster copilot flow

```mermaid
sequenceDiagram
    actor AD as Adjuster
    participant AC as Adjuster copilot
    participant POL as Policy MCP + RAG
    participant FR as Fraud model
    participant LT as Correspondence MCP
    AD->>AC: open claim CLM-55821
    AC->>POL: policy form HO-3 edition, state amendments, endorsements
    AC-->>AD: file summary, coverage analysis with clause citations,<br/>open questions, fraud model score + top factors (from model)
    AD->>AD: decides coverage and settlement
    AD->>AC: draft the coverage letter for partial coverage
    AC->>LT: draft with required state language and clause citations
    LT-->>AD: draft for review
    AD->>LT: edits and approves, letter sent by adjuster
```

## 7. Non-functional requirements

| Area | Target |
|---|---|
| Availability | 99.9%; phone intake remains as fallback |
| Latency | First token under 1.5 s; p95 turn 20 s (documents and photos are processed asynchronously) |
| Surge | 15x average during catastrophe events |
| Accuracy | FNOL required fields complete at least 97%; coverage citations correct at least 98% on adjuster-reviewed set |
| Fairness | No unfair discrimination in triage, fraud referral or underwriting assistance; tested by protected class proxies where permitted |
| Compliance | State unfair claims settlement practices acts, NAIC AI model bulletin, state AI fairness laws (for example Colorado), EU AI Act for life and health pricing, GDPR, HIPAA for health-related claims where applicable, Solvency II governance |

## 8. Discussion questions for students

1. Why does the FNOL agent never say "not covered", even when the policy clearly excludes the loss?
2. The vision model estimates damage from photos. Where in the flow is that output allowed, and where must it not be used?
3. How do you test the fraud model and the copilot for unfair discrimination?
4. During a hurricane, 200,000 policyholders try to file in 12 hours. Design the admission and outreach strategy.
