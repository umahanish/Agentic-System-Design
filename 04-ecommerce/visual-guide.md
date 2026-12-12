# E-commerce: visual guide

**Files in this scenario:** [README](README.md) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · Visual guide (this file) · [Production readiness](production-readiness.md) · [Starter code](../implementations/domains/ecommerce/README.md)

This page explains the scenario with pictures first. Read it top to bottom with students, or put one picture on the screen at a time. The animated pictures play on GitHub and in any browser.

## 1. Animated walk-through: a shopper returns damaged headphones

![Animated flow: a shopper returns damaged headphones](../assets/ecommerce-flow.svg)

Ask students to say out loud what happens at each numbered box before the caption appears.

## 2. The whole system on one page

```mermaid
mindmap
  root((E-commerce agentic system))
    Users
      Shoppers
      Sellers
      Support staff
    Agents
      Shopping agent
      Order support agent
      Seller assistant
    Tools
      Catalog search
      Product details
      Cart
      Order management
      Carrier tracking
      Listing drafts
    Guardrails
      Reviews treated as untrusted text
      Refund limit and abuse score
      Sponsored items labelled
      Seller approves listings
    Scale
      289 req/s peak (flash sale)
      53 agent pods
      $0.014 per request
```

## 3. The user's journey and how they feel

Scores run from 1 (frustrated) to 5 (happy). The agent's job is to lift the low points fast.

```mermaid
journey
  title Shopper journey: a shopper returns damaged headphones
  section Problem
    Headphones arrive broken: 1: Shopper
    Opens chat: 3: Shopper
  section Return
    Agent finds the order: 4: Shopper
    Gets return label: 5: Shopper
    Confirms refund: 5: Shopper
  section After
    Drops parcel at carrier: 4: Shopper
    Refund arrives: 5: Shopper
```

## 4. State machine: return and refund

The workflow engine, not the model, owns these states. The agent can only request a move that the state machine allows.

```mermaid
stateDiagram-v2
  [*] --> Requested
  Requested --> EligibilityChecked
  EligibilityChecked --> LabelIssued
  LabelIssued --> InTransit
  InTransit --> Received
  Received --> Refunded
  Refunded --> [*]
  EligibilityChecked --> Denied: outside 30 days
  EligibilityChecked --> StaffReview: refund over limit
  Received --> Disputed: item not as described
```

## 5. Traffic mix at 1M requests a day

Percent of requests per route, from `tools/capacity_calculator.py`. The frontier tier is a small slice but a large share of the cost.

```mermaid
pie showData
  title Where 1M daily requests go (E-commerce)
  "Semantic cache hit" : 25
  "Small tier: product discovery" : 45
  "Balanced tier: orders and returns" : 29
  "Frontier tier: complex disputes" : 1
```

## 6. Which tasks the agent may do alone

Each dot is a use case. As risk rises, autonomy falls. Nothing should sit in the top-right corner.

```mermaid
quadrantChart
  title E-commerce use cases: risk versus autonomy
  x-axis Low risk --> High risk
  y-axis Human does it --> Agent does it alone
  quadrant-1 Danger zone - add approval
  quadrant-2 Automate freely
  quadrant-3 Rarely needed
  quadrant-4 Agent drafts, human decides
  Shipping policy FAQ: [0.15, 0.9]
  Product search: [0.15, 0.85]
  Track order: [0.2, 0.8]
  Start a return: [0.45, 0.6]
  Refund under limit: [0.6, 0.4]
  Refund over limit: [0.85, 0.15]
```

## 7. Prototype to production timeline

```mermaid
timeline
  title E-commerce: prototype to production
  Prototype : Catalog search agent on a product sample
  Pilot : Logged-in shoppers in one country, returns read-only
  Production : Returns policy engine, abuse score, untrusted review wrapper
  Scale : Black Friday waiting room, batch enrichment, cache 25% of traffic
```

## 8. Guardrail decision tree: issue a refund

Deterministic checks run before any person is asked. The model never decides these answers itself.

```mermaid
flowchart TD
  A["Agent wants to: Issue a refund"] --> G1
  G1{"Is the order inside the return window?"}
  G1 -- "no" --> N1["Explain the policy"]
  G1 -- "yes" --> G2
  G2{"Is the abuse score low?"}
  G2 -- "no" --> N2["Send to fraud review"]
  G2 -- "yes" --> G3
  G3{"Is the amount under the auto-refund limit?"}
  G3 -- "no" --> N3["Staff member approves first"]
  G3 -- "yes" --> H
  H["Shopper confirms the refund"] --> X["Tool gateway executes once<br/>with an idempotency key"]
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

The [starter code for e-commerce](../implementations/domains/ecommerce/README.md) runs this exact story. Run it offline with no API key:

```bash
cd implementations
python run.py --domain ecommerce --mock --demo
```
