# Healthcare: visual guide

**Files in this scenario:** [README](README.md) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · Visual guide (this file) · [Production readiness](production-readiness.md) · [Starter code](../implementations/domains/healthcare/README.md)

This page explains the scenario with pictures first. Read it top to bottom with students, or put one picture on the screen at a time. The animated pictures play on GitHub and in any browser.

## 1. Animated walk-through: a patient books a follow-up visit

![Animated flow: a patient books a follow-up visit](../assets/healthcare-flow.svg)

Ask students to say out loud what happens at each numbered box before the caption appears.

## 2. The whole system on one page

```mermaid
mindmap
  root((Healthcare agentic system))
    Users
      Patients
      Clinicians
      Revenue-cycle staff
    Agents
      Care-navigation agent
      Clinician copilot
      Prior-auth lead + sub-agents
      Triage workflow (not a free agent)
    Tools
      FHIR
      Scheduling
      Eligibility X12 270/271
      Payer prior-auth
      Patient messaging
    Guardrails
      Emergency red-flag check first
      PHI tagging and masking
      No diagnosis or prescribing
      Clinician signs every note
    Scale
      46 req/s peak
      21 agent pods
      $0.046 per request
```

## 3. The user's journey and how they feel

Scores run from 1 (frustrated) to 5 (happy). The agent's job is to lift the low points fast.

```mermaid
journey
  title Patient journey: a patient books a follow-up visit
  section Before the visit
    Opens patient portal: 4: Patient
    Asks for a follow-up: 3: Patient
    Agent checks coverage: 4: Patient
  section Booking
    Sees three open slots: 5: Patient
    Confirms Tuesday 10:30: 5: Patient
  section After
    Gets SMS and prep steps: 5: Patient
    Gets a reminder the day before: 4: Patient
```

## 4. State machine: appointment booking

The workflow engine, not the model, owns these states. The agent can only request a move that the state machine allows.

```mermaid
stateDiagram-v2
  [*] --> Requested
  Requested --> EligibilityChecked
  EligibilityChecked --> SlotsOffered
  SlotsOffered --> SlotHeld
  SlotHeld --> Confirmed
  Confirmed --> Reminded
  Reminded --> Completed
  Completed --> [*]
  SlotHeld --> Expired: hold timeout 10 min
  Requested --> Escalated: red flag found
  Confirmed --> Cancelled: patient cancels
```

## 5. Traffic mix at 1M requests a day

Percent of requests per route, from `tools/capacity_calculator.py`. The frontier tier is a small slice but a large share of the cost.

```mermaid
pie showData
  title Where 1M daily requests go (Healthcare)
  "Semantic cache hit" : 15
  "Small tier: simple navigation" : 35
  "Balanced tier: clinical agent loop" : 47
  "Frontier tier: complex prior auth" : 3
```

## 6. Which tasks the agent may do alone

Each dot is a use case. As risk rises, autonomy falls. Nothing should sit in the top-right corner.

```mermaid
quadrantChart
  title Healthcare use cases: risk versus autonomy
  x-axis Low risk --> High risk
  y-axis Human does it --> Agent does it alone
  quadrant-1 Danger zone - add approval
  quadrant-2 Automate freely
  quadrant-3 Rarely needed
  quadrant-4 Agent drafts, human decides
  Clinic hours FAQ: [0.15, 0.9]
  Book appointment: [0.35, 0.7]
  Chart summary: [0.55, 0.4]
  Draft visit note: [0.7, 0.3]
  Prior-auth submission: [0.8, 0.2]
  Symptom triage: [0.85, 0.1]
```

## 7. Prototype to production timeline

```mermaid
timeline
  title Healthcare: prototype to production
  Prototype : Notebook agent, synthetic patients, 4 FHIR tools
  Pilot : 2 clinics, SMART on FHIR login, PHI redaction, every draft reviewed
  Production : Red-flag detector, tool gateway, BAA-only model gateway, evals per specialty
  Scale : Monday-morning autoscaling, CDC from the EHR, regional failover
```

## 8. Guardrail decision tree: send a prescription refill request

Deterministic checks run before any person is asked. The model never decides these answers itself.

```mermaid
flowchart TD
  A["Agent wants to: Send a prescription refill request"] --> G1
  G1{"Is the drug on the refill-allowed list?"}
  G1 -- "no" --> N1["Hand to clinician"]
  G1 -- "yes" --> G2
  G2{"Has the patient had a visit in the last 12 months?"}
  G2 -- "no" --> N2["Book a visit instead"]
  G2 -- "yes" --> G3
  G3{"Any red-flag symptoms in the message?"}
  G3 -- "no" --> N3["Route to urgent care line"]
  G3 -- "yes" --> H
  H["Clinician reviews and signs"] --> X["Tool gateway executes once<br/>with an idempotency key"]
  X --> L["Audit log and trace"]
  classDef stop fill:#fee2e2,stroke:#dc2626,color:#7f1d1d
  classDef human fill:#fce7f3,stroke:#db2777,color:#831843
  classDef ok fill:#dcfce7,stroke:#16a34a,color:#14532d
  class N1,N2,N3 stop
  class H human
  class X,L ok
```

## 9. Shared building blocks, animated

These pictures apply to every scenario. Full explanations are in the [reference architecture visual guide](../00-reference-architecture/visual-guide.md).

| Picture | What it shows |
|---|---|
| ![Agent loop](../assets/agent-loop.svg) | The think, act, observe loop inside guardrails |
| ![Guardrail layers](../assets/guardrail-layers.svg) | Threats stopped at different layers |
| ![HITL levels](../assets/hitl-levels.svg) | Approval levels L0 to L4 |

## 10. Try it in code

The [starter code for healthcare](../implementations/domains/healthcare/README.md) runs this exact story. Run it offline with no API key:

```bash
cd implementations
python run.py --domain healthcare --mock --demo
```
