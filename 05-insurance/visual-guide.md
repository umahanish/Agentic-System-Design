# Insurance: visual guide

**Files in this scenario:** [README](README.md) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · Visual guide (this file) · [Production readiness](production-readiness.md) · [Starter code](../implementations/domains/insurance/README.md)

This page explains the scenario with pictures first. Read it top to bottom with students, or put one picture on the screen at a time. The animated pictures play on GitHub and in any browser.

## 1. Animated walk-through: a driver reports a car accident (FNOL)

![Animated flow: a driver reports a car accident (FNOL)](../assets/insurance-flow.svg)

Ask students to say out loud what happens at each numbered box before the caption appears.

## 2. The whole system on one page

```mermaid
mindmap
  root((Insurance agentic system))
    Users
      Policyholders
      Brokers
      Adjusters
      Underwriters
    Agents
      FNOL intake agent
      Claim status agent
      Adjuster copilot
      Underwriting assistant
    Tools
      Policy admin
      Claims
      Documents and vision
      Vendor dispatch
      Claim payments
      Correspondence
    Guardrails
      No coverage decision by the agent
      Explainable fraud score
      Fairness tests on models
      Adjuster approves payments
    Scale
      174 req/s peak (storm)
      105 agent pods
      $0.065 per request
```

## 3. The user's journey and how they feel

Scores run from 1 (frustrated) to 5 (happy). The agent's job is to lift the low points fast.

```mermaid
journey
  title Policyholder journey: a driver reports a car accident (FNOL)
  section Accident
    Car is hit: 1: Policyholder
    Opens the app: 3: Policyholder
  section Report
    Uploads photos: 4: Policyholder
    Answers missing questions: 4: Policyholder
    Gets claim number: 5: Policyholder
  section After
    Tow truck booked: 5: Policyholder
    Adjuster decision letter: 4: Policyholder
```

## 4. State machine: claim

The workflow engine, not the model, owns these states. The agent can only request a move that the state machine allows.

```mermaid
stateDiagram-v2
  [*] --> Reported
  Reported --> Triaged
  Triaged --> Investigating
  Investigating --> Estimated
  Estimated --> Decided
  Decided --> Paid
  Paid --> Closed
  Closed --> [*]
  Triaged --> SIU: high fraud score
  Decided --> Denied: not covered
  Paid --> Reopened: supplement found
```

## 5. Traffic mix at 1M requests a day

Percent of requests per route, from `tools/capacity_calculator.py`. The frontier tier is a small slice but a large share of the cost.

```mermaid
pie showData
  title Where 1M daily requests go (Insurance)
  "Semantic cache hit" : 15
  "Small tier: claim status" : 35
  "Balanced tier: FNOL and coverage" : 46
  "Frontier tier: complex coverage and fraud" : 4
```

## 6. Which tasks the agent may do alone

Each dot is a use case. As risk rises, autonomy falls. Nothing should sit in the top-right corner.

```mermaid
quadrantChart
  title Insurance use cases: risk versus autonomy
  x-axis Low risk --> High risk
  y-axis Human does it --> Agent does it alone
  quadrant-1 Danger zone - add approval
  quadrant-2 Automate freely
  quadrant-3 Rarely needed
  quadrant-4 Agent drafts, human decides
  How to file FAQ: [0.15, 0.9]
  Claim status: [0.15, 0.85]
  FNOL intake: [0.35, 0.65]
  Damage estimate: [0.55, 0.4]
  Coverage decision: [0.85, 0.15]
  Claim payment: [0.85, 0.08]
```

## 7. Prototype to production timeline

```mermaid
timeline
  title Insurance: prototype to production
  Prototype : FNOL chat over a test claims system
  Pilot : Auto claims in one state, adjuster reviews every claim
  Production : Vision workers, triage rules, explainable fraud score, fairness tests
  Scale : Catastrophe surge mode, async document queue, 15x peaks
```

## 8. Guardrail decision tree: approve a claim payment

Deterministic checks run before any person is asked. The model never decides these answers itself.

```mermaid
flowchart TD
  A["Agent wants to: Approve a claim payment"] --> G1
  G1{"Is the loss covered by the policy edition in force?"}
  G1 -- "no" --> N1["Adjuster reviews coverage"]
  G1 -- "yes" --> G2
  G2{"Is the fraud score below the referral threshold?"}
  G2 -- "no" --> N2["Refer to special investigations"]
  G2 -- "yes" --> G3
  G3{"Is the amount within the adjuster's authority?"}
  G3 -- "no" --> N3["Supervisor approves first"]
  G3 -- "yes" --> H
  H["Licensed adjuster approves"] --> X["Tool gateway executes once<br/>with an idempotency key"]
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

The [starter code for insurance](../implementations/domains/insurance/README.md) runs this exact story. Run it offline with no API key:

```bash
cd implementations
python run.py --domain insurance --mock --demo
```
