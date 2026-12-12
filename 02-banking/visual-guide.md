# Banking: visual guide

**Files in this scenario:** [README](README.md) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · Visual guide (this file) · [Production readiness](production-readiness.md) · [Starter code](../implementations/domains/banking/README.md)

This page explains the scenario with pictures first. Read it top to bottom with students, or put one picture on the screen at a time. The animated pictures play on GitHub and in any browser.

## 1. Animated walk-through: a customer sends money to a new payee

![Animated flow: a customer sends money to a new payee](../assets/banking-flow.svg)

Ask students to say out loud what happens at each numbered box before the caption appears.

## 2. The whole system on one page

```mermaid
mindmap
  root((Banking agentic system))
    Users
      Retail customers
      Contact-center staff
      Fraud and AML analysts
    Agents
      Servicing agent
      Payments agent (intent only)
      Disputes agent
      Fraud copilot (read only)
      AML copilot
    Tools
      Accounts
      Cards
      Payments engine
      Case management
      KYC screening
    Guardrails
      Account and card tokenization
      Social-engineering detector
      Strong customer authentication
      Analyst approval on cases
    Scale
      69 req/s peak
      17 agent pods
      $0.022 per request
```

## 3. The user's journey and how they feel

Scores run from 1 (frustrated) to 5 (happy). The agent's job is to lift the low points fast.

```mermaid
journey
  title Customer journey: a customer sends money to a new payee
  section Start
    Logs in with passkey: 5: Customer
    Asks to pay landlord: 4: Customer
  section Payment
    Agent fills payment details: 4: Customer
    Sees scam warning: 3: Customer
    Approves with passkey: 4: Customer
  section After
    Gets receipt: 5: Customer
    Sees payment in history: 5: Customer
```

## 4. State machine: payment intent

The workflow engine, not the model, owns these states. The agent can only request a move that the state machine allows.

```mermaid
stateDiagram-v2
  [*] --> Drafted
  Drafted --> Validated
  Validated --> Screened
  Screened --> AwaitingSCA
  AwaitingSCA --> Executed
  Executed --> Settled
  Settled --> [*]
  Validated --> Rejected: over daily limit
  Screened --> Held: sanctions hit
  AwaitingSCA --> Abandoned: no approval in 5 min
```

## 5. Traffic mix at 1M requests a day

Percent of requests per route, from `tools/capacity_calculator.py`. The frontier tier is a small slice but a large share of the cost.

```mermaid
pie showData
  title Where 1M daily requests go (Banking)
  "Semantic cache hit" : 20
  "Small tier: balance and transactions" : 40
  "Balanced tier: servicing and payments" : 38
  "Frontier tier: fraud and AML cases" : 2
```

## 6. Which tasks the agent may do alone

Each dot is a use case. As risk rises, autonomy falls. Nothing should sit in the top-right corner.

```mermaid
quadrantChart
  title Banking use cases: risk versus autonomy
  x-axis Low risk --> High risk
  y-axis Human does it --> Agent does it alone
  quadrant-1 Danger zone - add approval
  quadrant-2 Automate freely
  quadrant-3 Rarely needed
  quadrant-4 Agent drafts, human decides
  Branch hours FAQ: [0.15, 0.9]
  Show balance: [0.2, 0.85]
  Freeze card: [0.4, 0.7]
  Dispute a charge: [0.6, 0.4]
  Send a payment: [0.8, 0.25]
  File a SAR: [0.85, 0.08]
```

## 7. Prototype to production timeline

```mermaid
timeline
  title Banking: prototype to production
  Prototype : Sandbox core banking, read-only tools
  Pilot : Staff-only assistant in the contact center, every answer reviewed
  Production : Customers in app, tokenization, payments engine owns money movement, SCA
  Scale : Payday peaks, per-tenant quotas, in-region model gateway
```

## 8. Guardrail decision tree: send money to a new payee

Deterministic checks run before any person is asked. The model never decides these answers itself.

```mermaid
flowchart TD
  A["Agent wants to: Send money to a new payee"] --> G1
  G1{"Is the amount within the daily limit?"}
  G1 -- "no" --> N1["Reject with limit message"]
  G1 -- "yes" --> G2
  G2{"Does sanctions screening pass?"}
  G2 -- "no" --> N2["Hold for compliance"]
  G2 -- "yes" --> G3
  G3{"Is the fraud risk score below the threshold?"}
  G3 -- "no" --> N3["Call-back from fraud team"]
  G3 -- "yes" --> H
  H["Customer approves with passkey (SCA)"] --> X["Tool gateway executes once<br/>with an idempotency key"]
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

The [starter code for banking](../implementations/domains/banking/README.md) runs this exact story. Run it offline with no API key:

```bash
cd implementations
python run.py --domain banking --mock --demo
```
