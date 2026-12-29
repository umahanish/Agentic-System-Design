# 01. Healthcare: Care Navigation, Clinician Copilot and Prior Authorization

**Files in this scenario:** README (this file) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · [Visual guide](visual-guide.md) · [Production readiness](production-readiness.md) · [Starter code](../implementations/domains/healthcare/README.md) · [Step-by-step agent demo](../agent-demos/healthcare-agent-demo/README.md) · [Build it on Google Cloud (Doha)](gcp-agentic-platform/README.md)

![Healthcare request flow, animated step by step](../assets/healthcare-flow.svg)

*The animation follows one request through the system. The [visual guide](visual-guide.md) has more pictures: mind map, user journey, state machine, risk chart and a guardrail decision tree.*

## 1. Business context

A regional health system with 40 hospitals and clinics wants to reduce phone-line wait times, give clinicians time back from documentation, and speed up prior authorization (the insurer approval needed before some treatments).

| Use case | Users | What the agent does | What the agent must never do |
|---|---|---|---|
| **Care navigation** | Patients | Answers questions about services, books and reschedules appointments, sends prep instructions, routes symptoms to the right level of care using approved triage protocols | Diagnose, prescribe, or delay emergency care |
| **Clinician copilot** | Doctors, nurses | Summarizes the chart before a visit, drafts visit notes and discharge instructions, answers questions about the patient's record with citations | Sign or file a clinical document without the clinician's review |
| **Prior authorization** | Revenue-cycle staff | Checks whether an order needs authorization, gathers evidence from the chart, fills the payer request, tracks the decision | Submit without staff approval, invent clinical facts |

## 2. Why an agent (and where not)

| Task | Pattern | Reason |
|---|---|---|
| Clinic hours, parking, prep instructions | Semantic cache / single call | Static, non-personal |
| Book or move an appointment | Agent (balanced tier) | Multi-step: find provider, check eligibility, find slots, confirm |
| Symptom triage | **Workflow, not a free agent** | Must follow licensed protocols deterministically; model only extracts structured symptoms and explains |
| Chart summary | Single call with retrieval | One transformation, grounded in the record |
| Prior authorization | Multi-agent + durable workflow | Many steps, waits days for payer, needs evidence assembly and approval |

## 3. Prototype to production journey

| Stage | What was built | Key lesson |
|---|---|---|
| **0 Prototype** | Notebook agent with synthetic patients (Synthea data), FHIR sandbox, 4 tools: `search_patient`, `get_slots`, `book_slot`, `get_conditions` | Model was good at scheduling; it sometimes offered medical opinions, so clinical content needed hard limits |
| **1 Pilot** | Patient portal pilot for 2 clinics, staff copilot for 20 clinicians; SMART on FHIR login; PHI redaction in logs; human review of all clinical drafts | Clinicians edited 30% of draft notes; added specialty-specific templates and citations to chart sources |
| **2 Production v1** | All clinics; emergency red-flag escalation; triage protocol engine; prior-auth workflow with staff approval; audit log; business associate agreements with every vendor handling PHI | Prior-auth turnaround dropped from 5 days to under 2 for common procedures |
| **3 Scale** | 1M requests/day across patient, clinician and back-office channels; three model tiers; CDC from EHR; multi-region within the approved country | Monday 8am rush is 4x average; cache handles 15% of traffic |

## 4. High-level design

```mermaid
flowchart TB
    subgraph CH["Channels"]
        PORTAL["Patient portal<br/>and mobile app"]
        IVR["Phone line<br/>speech to text"]
        EHRUI["Clinician view<br/>embedded in EHR<br/>SMART on FHIR launch"]
        RCM["Revenue-cycle<br/>staff console"]
    end

    subgraph EDGE["Edge"]
        GW["API gateway<br/>patient OIDC, clinician SSO,<br/>rate limits"]
    end

    subgraph SAFE["Safety layer"]
        RED["Emergency red-flag detector<br/>deterministic rules + classifier<br/>runs FIRST on every message"]
        IG["Input guardrails<br/>PHI tagging, injection check"]
        SC["Semantic cache<br/>non-personal content only"]
        RT["Router<br/>intent, risk, tier"]
    end

    subgraph AGENTS["Agent core"]
        NAV["Care-navigation agent"]
        TRI["Triage workflow<br/>protocol engine decides,<br/>model extracts and explains"]
        COP["Clinician copilot agent"]
        PA["Prior-auth lead agent"]
        PAE["Evidence sub-agent<br/>read-only chart access"]
        PAR["Payer-rules sub-agent"]
        WF["Durable workflow<br/>prior-auth case"]
    end

    subgraph TOOLS["Tool layer: MCP servers behind tool gateway"]
        TGW["Tool gateway<br/>SMART scopes, policy,<br/>idempotency, audit"]
        FHIR["FHIR MCP<br/>Patient, Encounter, Condition,<br/>Observation, MedicationRequest"]
        SCHED["Scheduling MCP"]
        ELIG["Eligibility MCP<br/>X12 270/271"]
        PAYER["Payer PA MCP<br/>Da Vinci CRD/DTR/PAS, X12 278"]
        MSG["Patient messaging MCP"]
        TERM["Terminology MCP<br/>SNOMED CT, ICD-10, LOINC, RxNorm"]
        HITL["Approval service<br/>clinician sign-off,<br/>RCM approval"]
    end

    subgraph KNOW["Knowledge"]
        RAG["RAG: clinical policies,<br/>payer medical policies,<br/>patient education"]
        PROTO["Triage protocol library<br/>licensed, versioned"]
    end

    subgraph DATA["Systems of record"]
        EHR[("EHR")]
        PM[("Practice management<br/>and scheduling")]
        CDC["CDC / FHIR subscriptions"]
        AUD[("Audit log<br/>HIPAA access log")]
    end

    MGW["Model gateway<br/>providers under BAA only,<br/>in-country regions"]

    PORTAL & IVR --> GW
    EHRUI & RCM --> GW
    GW --> RED
    RED -- "red flag" --> EMER["Emergency message<br/>call emergency services,<br/>warm transfer to nurse"]
    RED -- "no red flag" --> IG --> SC
    SC -- "miss" --> RT
    RT --> NAV & TRI & COP & PA
    PA --> PAE & PAR
    PA --> WF
    NAV & COP & PAE & PAR --> TGW
    TGW --> FHIR & SCHED & ELIG & PAYER & MSG & TERM
    TGW <--> HITL
    TRI --> PROTO
    NAV & COP & PAR --> RAG
    FHIR & SCHED & ELIG --> EHR & PM
    EHR --> CDC --> RAG
    CDC --> SC
    AGENTS <--> MGW
    TOOLS --> AUD
```

### Components unique to healthcare

| Component | Why it exists |
|---|---|
| Emergency red-flag detector | Chest pain, stroke signs, suicidal intent and similar must trigger an immediate, deterministic response before any model reasoning |
| Triage protocol engine | Clinical triage must follow licensed, physician-approved protocols; the model is used for language understanding only |
| FHIR MCP server | Standard, permission-aware access to EHR data with SMART scopes (`patient/*.read`, `user/Observation.read`) |
| Terminology MCP | Maps free text to coded concepts; prevents the model from inventing codes |
| Prior-auth workflow | Payer decisions take hours or days; state must persist durably |
| Clinician sign-off | Every clinical document drafted by AI is reviewed and signed by a licensed clinician |

## 5. Main request flow: patient books an appointment

```mermaid
sequenceDiagram
    autonumber
    actor P as Patient
    participant GW as Gateway
    participant RF as Red-flag detector
    participant RT as Router
    participant NAV as Navigation agent
    participant TG as Tool gateway
    participant FH as FHIR / Scheduling MCP
    participant EL as Eligibility MCP

    P->>GW: "I need to see a dermatologist about a rash, next week if possible"
    GW->>RF: message + patient context
    RF-->>GW: no red flags
    GW->>RT: classify
    RT-->>NAV: intent=book_appointment, tier=balanced, risk=medium
    NAV->>TG: search_providers(specialty=dermatology, near=patient_zip)
    TG->>FH: query with patient-scoped token
    FH-->>NAV: 3 providers in network
    NAV->>TG: check_eligibility(service=specialist_visit)
    TG->>EL: X12 270
    EL-->>NAV: covered, referral required = no
    NAV->>TG: get_slots(providers, next 7 days)
    FH-->>NAV: 5 slots
    NAV-->>P: offers 3 slots with locations
    P->>NAV: "Tuesday 10:30 please"
    NAV->>TG: book_slot(slot_id) [L1 user confirm captured]
    TG->>FH: create Appointment
    FH-->>NAV: confirmed
    NAV-->>P: confirmation + prep instructions (from approved education content)
```

## 6. Prior authorization flow (multi-agent, long-running)

```mermaid
sequenceDiagram
    autonumber
    participant EHR as EHR order event
    participant WF as Prior-auth workflow
    participant PA as Lead agent
    participant PR as Payer-rules agent
    participant EV as Evidence agent
    participant RCM as RCM specialist
    participant PY as Payer

    EHR->>WF: new MRI order (CDC event)
    WF->>PA: start case
    PA->>PR: does this payer require PA for this CPT and diagnosis?
    PR-->>PA: yes, criteria: 6 weeks conservative therapy + exam findings (policy cited)
    PA->>EV: find evidence for each criterion in the chart
    EV-->>PA: PT notes x8 over 7 weeks (cited), exam findings (cited), 1 criterion unclear
    PA->>WF: draft request + evidence map + gap
    WF->>RCM: approval task (L3) with draft and citations
    RCM-->>WF: approve after adding note from ordering doctor
    WF->>PY: submit (Da Vinci PAS / X12 278)
    PY-->>WF: pended, more info needed (2 days later)
    WF->>PA: resume with payer question
    PA-->>RCM: proposed response + evidence
    RCM-->>WF: approve
    WF->>PY: submit additional info
    PY-->>WF: approved
    WF->>EHR: update order status, notify patient
```

## 7. Non-functional requirements

| Area | Target |
|---|---|
| Availability | 99.9% agent; phone tree and nurse line remain as manual fallback |
| Latency | Patient chat first token under 1.5 s; copilot chart summary under 10 s; p95 turn 15 s |
| Accuracy | Zero unsafe triage downgrades in eval; chart summary factual precision at least 98% on clinician-reviewed set |
| Privacy | PHI only to vendors under BAA; minimum necessary; in-country processing |
| Compliance | HIPAA Privacy and Security Rules, 42 CFR Part 2 where applicable, state privacy laws, information-blocking rules |

## 8. Discussion questions for students

1. Why is triage a workflow and not a free agent? What would go wrong if the model chose the disposition?
2. The clinician copilot reads the whole chart. How do you keep context small and still accurate for a patient with 15 years of records?
3. Which prior-auth steps can be fully automated, and which must stay with a human? Why?
4. How would you design for a patient who writes in Spanish to a clinic whose content is only in English?
