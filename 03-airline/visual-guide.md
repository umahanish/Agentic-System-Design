# Airline: visual guide

**Files in this scenario:** [README](README.md) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · Visual guide (this file) · [Production readiness](production-readiness.md) · [Starter code](../implementations/domains/airline/README.md)

This page explains the scenario with pictures first. Read it top to bottom with students, or put one picture on the screen at a time. The animated pictures play on GitHub and in any browser.

## 1. Animated walk-through: a cancelled flight is rebooked during a storm

![Animated flow: a cancelled flight is rebooked during a storm](../assets/airline-flow.svg)

Ask students to say out loud what happens at each numbered box before the caption appears.

## 2. The whole system on one page

```mermaid
mindmap
  root((Airline agentic system))
    Users
      Passengers
      Airport staff
      Ops controllers
    Agents
      Rebooking agent
      Customer service agent
      Baggage agent
      Ops copilot
    Tools
      PNR and booking
      Availability and seat hold
      Ticketing and EMD
      Baggage tracing
      Notifications
    Guardrails
      Passport and payment tokenization
      Compensation from rules engine only
      Supervisor override for exceptions
      Idempotent ticket reissue
    Scale
      231 req/s peak (storm)
      70 agent pods
      $0.026 per request
```

## 3. The user's journey and how they feel

Scores run from 1 (frustrated) to 5 (happy). The agent's job is to lift the low points fast.

```mermaid
journey
  title Passenger journey: a cancelled flight is rebooked during a storm
  section Disruption
    Flight cancelled: 1: Passenger
    Gets push notification: 3: Passenger
  section Rebooking
    Asks for tonight's flight: 3: Passenger
    Sees two options: 4: Passenger
    Accepts 19:40 flight: 5: Passenger
  section After
    Gets boarding pass: 5: Passenger
    Gets meal voucher: 4: Passenger
```

## 4. State machine: rebooking

The workflow engine, not the model, owns these states. The agent can only request a move that the state machine allows.

```mermaid
stateDiagram-v2
  [*] --> Disrupted
  Disrupted --> OptionsComputed
  OptionsComputed --> OptionOffered
  OptionOffered --> SeatHeld
  SeatHeld --> Accepted
  Accepted --> TicketReissued
  TicketReissued --> Notified
  Notified --> [*]
  SeatHeld --> OptionOffered: hold expired
  OptionOffered --> AgentQueue: no option fits
  TicketReissued --> Retry: ticketing timeout
```

## 5. Traffic mix at 1M requests a day

Percent of requests per route, from `tools/capacity_calculator.py`. The frontier tier is a small slice but a large share of the cost.

```mermaid
pie showData
  title Where 1M daily requests go (Airline)
  "Semantic cache hit" : 15
  "Small tier: status and check-in" : 45
  "Balanced tier: rebooking and servicing" : 38
  "Frontier tier: complex itinerary repair" : 2
```

## 6. Which tasks the agent may do alone

Each dot is a use case. As risk rises, autonomy falls. Nothing should sit in the top-right corner.

```mermaid
quadrantChart
  title Airline use cases: risk versus autonomy
  x-axis Low risk --> High risk
  y-axis Human does it --> Agent does it alone
  quadrant-1 Danger zone - add approval
  quadrant-2 Automate freely
  quadrant-3 Rarely needed
  quadrant-4 Agent drafts, human decides
  Baggage allowance FAQ: [0.15, 0.9]
  Flight status: [0.15, 0.85]
  Seat change: [0.35, 0.65]
  Rebook after cancellation: [0.55, 0.4]
  Compensation voucher: [0.75, 0.25]
  Waive fare rules: [0.85, 0.1]
```

## 7. Prototype to production timeline

```mermaid
timeline
  title Airline: prototype to production
  Prototype : Agent over a test PNR system, status and rebooking tools
  Pilot : One hub, web chat only, agents review rebookings
  Production : IROPS waiting room, precomputed options, EU261 and DOT rules engine
  Scale : 20x storm peaks, surge quotas, multi-region model gateway
```

## 8. Guardrail decision tree: issue a compensation voucher

Deterministic checks run before any person is asked. The model never decides these answers itself.

```mermaid
flowchart TD
  A["Agent wants to: Issue a compensation voucher"] --> G1
  G1{"Is the passenger eligible under EU261, UK261 or DOT rules?"}
  G1 -- "no" --> N1["Explain the rule, no voucher"]
  G1 -- "yes" --> G2
  G2{"Is the amount from the rules engine, not the model?"}
  G2 -- "no" --> N2["Block and alert"]
  G2 -- "yes" --> G3
  G3{"Is the amount within the agent's authority limit?"}
  G3 -- "no" --> N3["Supervisor approves first"]
  G3 -- "yes" --> H
  H["Passenger accepts the voucher"] --> X["Tool gateway executes once<br/>with an idempotency key"]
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

The [starter code for airline](../implementations/domains/airline/README.md) runs this exact story. Run it offline with no API key:

```bash
cd implementations
python run.py --domain airline --mock --demo
```
