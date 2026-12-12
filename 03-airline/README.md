# 03. Airline: Disruption Management and Customer Service

**Files in this scenario:** README (this file) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · [Visual guide](visual-guide.md) · [Production readiness](production-readiness.md) · [Starter code](../implementations/domains/airline/README.md) · [Step-by-step agent demo](../agent-demos/airline-agent-demo/README.md)

![Airline request flow, animated step by step](../assets/airline-flow.svg)

*The animation follows one request through the system. The [visual guide](visual-guide.md) has more pictures: mind map, user journey, state machine, risk chart and a guardrail decision tree.*

## 1. Business context

A network airline flying 900 flights a day. On a normal day customers ask about bags, seats and check-in. On a bad day (a hub snowstorm or an air traffic control ground stop) 300 flights cancel in two hours, 40,000 passengers need new itineraries, and the contact center queue reaches six hours. The airline wants agents that keep working on the worst day.

| Use case | Users | What the agent does | What the agent must never do |
|---|---|---|---|
| **Disruption rebooking** | Passengers | Explains what happened, offers rebooking options, rebooks, issues meal and hotel vouchers per policy, processes refunds when the passenger chooses | Promise compensation outside policy and law; rebook without the passenger's choice |
| **Customer service** | Passengers | Booking changes, seats, baggage allowance and delayed-bag tracking, special assistance requests, loyalty questions | Change a ticket's fare rules; override safety or security rules |
| **Ops control copilot** | Operations controllers | Summarizes the disruption, suggests passenger re-accommodation plans, drafts customer communications | Make operational safety decisions: crew legality, aircraft airworthiness, dispatch |
| **Airport staff assist** | Gate and desk agents | Quick answers on policies and rebooking options for the passenger in front of them | Bypass the departure control system |

## 2. Why an agent (and where not)

| Task | Pattern | Reason |
|---|---|---|
| Flight status, baggage allowance | Tool + template, semantic cache | High volume, deterministic |
| Rebooking after cancellation | Agent with tools + **precomputed options** | Choices depend on passenger preferences; inventory moves by the minute |
| Mass re-accommodation plan | **Optimization engine** + copilot explanation | It is an optimization problem; the model explains and drafts, the solver decides |
| Compensation eligibility (EU261, US DOT refunds) | **Rules engine** | Legal rules, must be exact and auditable |
| Crew and aircraft decisions | Out of scope for AI agents | Safety-critical, regulated, human controllers with certified systems |

## 3. Prototype to production journey

| Stage | What was built | Key lesson |
|---|---|---|
| **0 Prototype** | Agent on a passenger service system (PSS) test environment; tools for PNR read, availability, rebook | Agent sometimes offered seats that were gone by the time the passenger chose; needed inventory holds |
| **1 Pilot** | App chat for one hub's passengers during minor delays; read tools + rebooking with confirmation | Passengers mostly want "get me home today"; preference capture (time, airport, cabin) made options much better |
| **2 Production v1** | All markets; compensation rules engine; voucher issuing; baggage tracking; ops copilot; payments through tokenized PSP | Real disruption showed the bottleneck was PSS API throughput, not the model |
| **3 Scale** | 1M requests/day normal, **20x surge** during irregular operations (IROPS); proactive outreach; precomputed rebooking | The winning move was proactive: offer new itineraries before passengers ask |

## 4. High-level design

```mermaid
flowchart TB
    subgraph CH["Channels"]
        APP["Mobile app and web"]
        MSGR["Messaging channels<br/>SMS, WhatsApp"]
        VOICE["Contact center voice"]
        OCC["Ops control center<br/>controller console"]
        AIRPORT["Airport staff tablets"]
    end

    subgraph EDGE["Edge"]
        GW["API gateway<br/>booking-reference auth,<br/>loyalty login, staff SSO"]
        WR["Waiting room and<br/>admission control<br/>(IROPS mode)"]
    end

    subgraph SAFE["Safety and efficiency"]
        IG["Input guardrails<br/>passport and payment tokenization,<br/>injection check"]
        SC["Semantic cache<br/>policies, allowances, FAQs"]
        RT["Router<br/>intent + disruption context"]
    end

    subgraph AGENTS["Agent core"]
        REB["Rebooking agent"]
        CS["Customer service agent"]
        BAG["Baggage agent"]
        OPSC["Ops copilot<br/>read-only + drafting"]
    end

    subgraph DET["Deterministic engines"]
        REACC["Re-accommodation optimizer<br/>precomputes options per PNR"]
        COMP["Compensation and refund<br/>rules engine<br/>EU261, UK261, US DOT, local"]
        FARE["Fare rules and<br/>ticketing engine"]
    end

    subgraph TOOLS["Tool layer: MCP behind tool gateway"]
        TGW["Tool gateway<br/>PNR scoping, policy,<br/>idempotency, audit"]
        PNR["PNR / booking MCP"]
        AVAIL["Availability and<br/>inventory hold MCP"]
        TKT["Ticketing and EMD MCP<br/>reissue, vouchers"]
        BAGT["Baggage tracing MCP"]
        NOTIF["Notifications MCP"]
        PAYT["Payments MCP<br/>tokenized PSP"]
        HITL["Approval service<br/>supervisor overrides"]
    end

    subgraph DATA["Systems of record and events"]
        PSS[("Passenger service system<br/>reservations, inventory, DCS")]
        OPSDB[("Ops systems<br/>flight status, schedule changes")]
        BAGS[("Baggage systems")]
        EVT["Event bus<br/>schedule change, delay,<br/>cancellation, gate change"]
        AUD[("Audit log")]
    end

    MGW["Model gateway<br/>multi-region, surge quotas"]
    RAG["RAG: conditions of carriage,<br/>policies, airport info"]

    APP & MSGR & VOICE & AIRPORT --> GW
    OCC --> GW
    GW --> WR --> IG --> SC
    SC -- "miss" --> RT --> REB & CS & BAG & OPSC
    REB --> REACC
    REB --> COMP
    REB & CS & BAG --> TGW
    TGW --> PNR & AVAIL & TKT & PAYT & BAGT & NOTIF
    CS --> FARE
    OPSC --> REACC
    TGW <--> HITL
    PNR & AVAIL & TKT --> PSS
    BAGT --> BAGS
    OPSDB --> EVT
    EVT --> REACC
    EVT --> NOTIF
    EVT --> SC
    AGENTS <--> MGW
    AGENTS <--> RAG
    TOOLS --> AUD
```

### Components unique to airline

| Component | Why it exists |
|---|---|
| Waiting room and admission control | During IROPS, traffic jumps 20x within minutes; the system admits users in priority order instead of failing for all |
| Re-accommodation optimizer | Computes the best rebooking options for every affected PNR as soon as a cancellation event arrives, before the passenger asks |
| Inventory hold | Holds the offered seats for a few minutes so the option the passenger picks is still available |
| Compensation rules engine | Passenger-rights law is exact (distance bands, delay thresholds, extraordinary circumstances); a rules engine with legal sign-off decides |
| Event-driven proactive outreach | Schedule-change events trigger messages with options, reducing inbound volume |

## 5. Main request flow: cancelled flight, proactive rebooking

```mermaid
sequenceDiagram
    autonumber
    participant OPS as Ops systems
    participant EVT as Event bus
    participant OPZ as Re-accommodation optimizer
    participant NOT as Notifications
    actor P as Passenger
    participant REB as Rebooking agent
    participant AV as Availability MCP
    participant TKT as Ticketing MCP
    participant CMP as Compensation engine

    OPS->>EVT: flight XY123 cancelled (weather)
    EVT->>OPZ: affected PNRs (182 passengers)
    OPZ->>OPZ: compute top 3 options per PNR, respecting connections and cabin
    OPZ->>NOT: push "Your flight is cancelled. Tap to see options"
    P->>REB: opens chat from notification
    REB->>OPZ: get_options(PNR)
    OPZ-->>REB: 3 options (precomputed, re-validated)
    REB->>AV: hold_seats(option_1, option_2, 10 min)
    REB-->>P: options with arrival times, plus refund choice
    P->>REB: "Option 2, and I need a hotel tonight"
    REB->>TKT: reissue(PNR, option_2) [L1 passenger choice]
    TKT-->>REB: new ticket numbers
    REB->>CMP: entitlements(PNR, cause=weather, delay=overnight, jurisdiction)
    CMP-->>REB: hotel + meals yes, cash compensation no (extraordinary circumstances), care and refund rights listed
    REB->>TKT: issue_hotel_voucher, issue_meal_voucher
    REB-->>P: new boarding info, vouchers, and a plain-language summary of rights
```

## 6. Ops copilot flow

The ops copilot helps controllers **communicate and re-accommodate**, never to decide flight operations:

1. Summarizes the disruption: affected flights, passengers with tight connections, unaccompanied minors, passengers needing special assistance.
2. Runs the optimizer with controller-chosen parameters and explains trade-offs ("plan B protects 94% of connections but uses 40 hotel rooms").
3. Drafts passenger messages and staff briefings for controller approval.

Crew legality and aircraft assignments stay in certified operational systems with human controllers.

## 7. Non-functional requirements

| Area | Target |
|---|---|
| Availability | 99.95%; degraded-but-working during IROPS is the key requirement |
| Latency | First token under 1.5 s; p95 turn 10 s; options shown within 5 s of chat open |
| Surge | 20x average within 15 minutes |
| Accuracy | Compensation decisions match the rules engine 100%; rebooking reissue success at least 99% |
| Compliance | EU261 / UK261, US DOT refund and assistance rules, accessibility rules (ACAA, EU PRM), PCI DSS, GDPR, APIS data rules |

## 8. Discussion questions for students

1. Why precompute rebooking options instead of letting each agent search availability live?
2. How do inventory holds interact with thousands of concurrent agents during IROPS? What expiry would you choose?
3. A passenger asks for EU261 compensation for a weather cancellation. Who decides, and how does the agent explain it without sounding evasive?
4. Which parts of the system would you deliberately leave **without** AI, and why?
