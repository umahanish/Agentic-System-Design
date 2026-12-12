# 02. Banking: Servicing, Payments and Fraud Operations

**Files in this scenario:** README (this file) · [Low-level design](lld.md) · [Security and guardrails](security-guardrails.md) · [Scaling to 1M requests](scale-1m.md) · [Visual guide](visual-guide.md) · [Production readiness](production-readiness.md) · [Starter code](../implementations/domains/banking/README.md) · [Step-by-step agent demo](../agent-demos/banking-agent-demo/README.md)

![Banking request flow, animated step by step](../assets/banking-flow.svg)

*The animation follows one request through the system. The [visual guide](visual-guide.md) has more pictures: mind map, user journey, state machine, risk chart and a guardrail decision tree.*

## 1. Business context

A retail bank with 8 million customers wants a digital assistant that resolves servicing requests end to end, and copilots that make fraud and anti-money-laundering (AML) analysts faster.

| Use case | Users | What the agent does | What the agent must never do |
|---|---|---|---|
| **Customer servicing** | Customers | Balances, transactions, card freeze/unfreeze, dispute a transaction, update preferences, explain fees | Reveal data without authentication; give investment or credit advice it is not licensed to give |
| **Payments assistant** | Customers | Pay existing payees, set up transfers between own accounts, schedule payments | Move money without strong customer authentication and explicit confirmation of the exact amount and payee |
| **Fraud analyst copilot** | Fraud team | Summarizes alerts, pulls related transactions and device signals, drafts case notes | Close or block accounts on its own |
| **AML / KYC copilot** | Compliance analysts | Reviews onboarding documents, summarizes adverse-media hits, drafts suspicious activity report (SAR) narratives | File a SAR or make a final AML decision; tip off the customer |

## 2. Why an agent (and where not)

| Task | Pattern | Reason |
|---|---|---|
| "What's my balance?" | Single tool call + template (small tier or no model) | Deterministic, high volume |
| "Why was I charged this fee?" | Agent with RAG + transactions | Combines account data with fee schedule |
| Dispute a card transaction | Agent + workflow | Multi-step: identify transaction, check eligibility, collect reason, open case, issue provisional credit per rules |
| Payment | **Workflow with an agent front end** | The agent collects intent; a deterministic payment flow does validation, SCA and execution |
| Fraud alert triage | Copilot agent (read-only) | Analysts decide; agent speeds up investigation |

## 3. Prototype to production journey

| Stage | What was built | Key lesson |
|---|---|---|
| **0 Prototype** | Agent on a core-banking sandbox with 5 tools; synthetic customers | The model computed interest and fees in text and got them wrong 8% of the time; moved all arithmetic into tools |
| **1 Pilot** | Employees-only pilot; OIDC login; read-only tools plus card freeze; transcripts reviewed by compliance | Customers ask the same 40 questions; semantic cache and templates handle a large share |
| **2 Production v1** | Public launch in app; payments with SCA; disputes workflow; fraud copilot; model risk validation; immutable audit | Model risk management required documented evals, limitations and monitoring before go-live |
| **3 Scale** | 1M requests/day; payday and month-end peaks; active-active regions; strict data residency | Peak at 9 am on payday is 6x average; card-freeze path given its own fast lane |

## 4. High-level design

```mermaid
flowchart TB
    subgraph CH["Channels"]
        APP["Mobile and web banking<br/>authenticated session"]
        CC["Contact center<br/>voice + agent assist"]
        OPS["Fraud and AML<br/>analyst workbench"]
    end

    subgraph EDGE["Edge and identity"]
        GW["API gateway<br/>device binding, session risk score,<br/>rate limits"]
        IDP["Identity and SCA service<br/>passkeys, app push approval"]
        RISK["Real-time fraud risk engine<br/>device, behavior, velocity"]
    end

    subgraph SAFE["Safety layer"]
        IG["Input guardrails<br/>PAN and account tokenization,<br/>injection classifier, social-engineering detector"]
        SC["Semantic cache<br/>rates, fees, how-to only"]
        RT["Router"]
    end

    subgraph AGENTS["Agent core"]
        SERV["Servicing agent"]
        PAY["Payments agent<br/>collects intent only"]
        DISP["Disputes agent + workflow"]
        FRD["Fraud copilot<br/>read-only"]
        AML["AML / KYC copilot<br/>read-only + drafting"]
    end

    subgraph DET["Deterministic engines"]
        PFLOW["Payment orchestration<br/>validation, limits, SCA,<br/>sanctions screening, execution"]
        FEES["Fee and interest calculator"]
        DRULES["Dispute rules engine<br/>card-network and<br/>regulatory timelines"]
    end

    subgraph TOOLS["Tool layer: MCP behind tool gateway"]
        ACC["Accounts MCP<br/>balances, transactions"]
        CARD["Cards MCP<br/>freeze, replace, limits"]
        PAYM["Payments MCP<br/>create payment intent"]
        CASE["Case management MCP"]
        KYC["KYC / screening MCP"]
        HITL["Approval service<br/>SCA, analyst review"]
    end

    subgraph DATA["Systems of record"]
        CORE[("Core banking")]
        CPROC[("Card processor")]
        CRM[("CRM and case system")]
        CDC["CDC events"]
        AUD[("Immutable audit")]
    end

    MGW["Model gateway<br/>in-region, no-retention terms"]
    RAG["RAG: product terms,<br/>fee schedules, procedures"]

    APP & CC --> GW
    OPS --> GW
    GW <--> IDP
    GW <--> RISK
    GW --> IG --> SC
    SC -- "miss" --> RT --> SERV & PAY & DISP & FRD & AML
    SERV --> ACC & CARD & CASE
    SERV --> FEES
    PAY --> PAYM --> PFLOW
    PFLOW <--> IDP
    DISP --> DRULES
    DISP --> CASE
    FRD & AML --> CASE & KYC & ACC
    AML --> HITL
    PFLOW --> HITL
    ACC & PAYM --> CORE
    CARD --> CPROC
    CASE --> CRM
    CORE --> CDC --> RAG
    CDC --> SC
    AGENTS <--> MGW
    AGENTS <--> RAG
    TOOLS --> AUD
```

### Components unique to banking

| Component | Why it exists |
|---|---|
| Real-time fraud risk engine | Every session and payment has a risk score; high-risk sessions limit what the agent may do |
| Identity and SCA service | Strong customer authentication (two factors, dynamic linking of amount and payee) before payments |
| Payment orchestration (deterministic) | The model never constructs or executes a payment; it creates a **payment intent** that a deterministic flow validates and executes |
| Fee and interest calculator | All arithmetic on money is done in code with decimal precision |
| Social-engineering detector | Spots scam patterns ("the bank's fraud team told me to move my money to a safe account") and interrupts with a warning |
| Dispute rules engine | Card-network and regulatory timelines are rules, not model judgment |

## 5. Main request flow: pay an existing payee

```mermaid
sequenceDiagram
    autonumber
    actor C as Customer
    participant GW as Gateway + risk
    participant PA as Payments agent
    participant TG as Tool gateway
    participant PF as Payment orchestration
    participant SCA as SCA service
    participant CORE as Core banking

    C->>GW: "Pay my landlord 1,200 for rent from checking"
    GW->>PA: session risk = low, assurance = 1
    PA->>TG: list_payees(name~"landlord")
    TG-->>PA: 1 match: "J. Smith Rentals", acct ending 4471 (existing payee)
    PA->>TG: create_payment_intent(from=checking, payee=pye_88, amount=1200.00, date=today)
    TG->>PF: validate: balance, limits, sanctions, fraud score
    PF-->>TG: intent pi_551 valid, requires SCA
    TG-->>PA: confirmation_required(pi_551)
    PA-->>C: confirmation card generated by code:<br/>"Pay J. Smith Rentals 1,200.00 from Checking ...2210 today"
    C->>SCA: approves with passkey (amount and payee bound to the challenge)
    SCA->>PF: SCA success for pi_551
    PF->>CORE: execute with idempotency key pi_551
    CORE-->>PF: payment id
    PF-->>PA: executed
    PA-->>C: "Done. Reference PMT-..., it will arrive today."
```

The model only proposes `create_payment_intent`. Validation, authentication and execution are deterministic, and the confirmation text comes from the intent, not from the model.

## 6. Fraud copilot flow

```mermaid
sequenceDiagram
    actor An as Fraud analyst
    participant FC as Fraud copilot
    participant ACC as Accounts MCP
    participant CASE as Case MCP
    An->>FC: open alert ALR-9921
    FC->>CASE: alert details, rule hits
    FC->>ACC: 90-day transactions, devices, logins, payees added
    FC-->>An: timeline, anomalies (new device + new payee + max transfer in 20 min),<br/>similar past cases, suggested next checks
    An->>An: decides: block card, call customer
    An->>FC: draft case note
    FC-->>An: draft note with evidence links
    An->>CASE: saves note (analyst's action)
```

## 7. Non-functional requirements

| Area | Target |
|---|---|
| Availability | 99.95% for servicing; card freeze path 99.99% (also available as a plain app button) |
| Latency | First token under 1 s; p95 turn 8 s |
| Accuracy | 100% correct amounts and payees in payment confirmations (deterministic); servicing task success at least 92% |
| Security | No payment without SCA; no PAN in prompts, logs or caches |
| Compliance | PCI DSS v4.0, GLBA, PSD2/SCA (EU), GDPR, BSA/AML, DORA (EU), model risk management guidance |

## 8. Discussion questions for students

1. Why does the payments agent create an *intent* instead of a payment? What attacks does that stop?
2. A customer under coercion (authorized push payment scam) asks the agent to move money. What signals and controls apply?
3. Which bank processes count as model risk under model risk management rules, and what documentation does validation need?
4. How would you prevent the AML copilot from "tipping off" a customer?
