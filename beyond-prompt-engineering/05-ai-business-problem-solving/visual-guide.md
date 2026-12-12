# Stage 5 visual guide: AI business problem solving

| | |
|---|---|
| ![Payback curve](../assets/roi-payback.svg) | ![Where the value comes from](../assets/value-waterfall.svg) |

## From pain to decision

```mermaid
flowchart LR
    P[Process that hurts] --> M[Map steps<br/>and time]
    M --> K{What kind of step?}
    K -- fixed rules --> A[Plain automation]
    K -- language --> G[Grounded assistant]
    K -- several steps --> AG[Agent with approval]
    K -- judgement --> H[Person, helped by AI]
    A & G & AG --> B[Baseline + ROI model]
    B --> C[One-page business case]
    C --> D{Sponsor decides}
    D -- go --> Pi[Pilot with a success measure]
    Pi --> R[Review against baseline]
    R -- scale --> S([Roll out with champions])
    R -- stop or change --> P
    style B fill:#e8f6ef,stroke:#1e8449
    style D fill:#fff4d6,stroke:#b9770e
```

## Choosing the first use case

```mermaid
quadrantChart
    title Value and ease of the service desk ideas
    x-axis Hard to do --> Easy to do
    y-axis Low value --> High value
    quadrant-1 Start here
    quadrant-2 Plan carefully
    quadrant-3 Skip for now
    quadrant-4 Quick wins
    Policy answers with citations: [0.85, 0.75]
    Ticket triage: [0.8, 0.7]
    Draft replies: [0.7, 0.55]
    Self-service unlock: [0.35, 0.85]
    Outage prediction: [0.15, 0.8]
```

## The ROI model in one picture

```mermaid
flowchart TD
    T[Tickets x minutes] --> D[Deflected by self-service]
    T --> As[Assisted: agents faster]
    D --> Hs[Hours saved]
    As --> Hs
    Rv[Review time] -. subtract .-> Hs
    Hs --> Bn[Benefit = hours x loaded cost]
    Ad[Adoption ramp] -. scales .-> D & As
    Bn --> N[Net per month]
    U[AI usage: tokens x price] -. subtract .-> N
    F[Platform + run] -. subtract .-> N
    N --> PB[Payback month]
    N --> NPV[3-year NPV]
    O[One-time: build + change] -. subtract .-> PB & NPV
```

## Which assumption matters (expected case, each moved 25%)

| Driver | NPV range | Spend your effort |
|---|---|---|
| Minutes per ticket | $441,302 to $920,325 | Measure carefully |
| Loaded hourly cost | $449,585 to $912,042 | Get it from finance |
| Tickets per month | $451,970 to $909,657 | Easy: from the ticketing system |
| Deflection rate | $568,858 to $792,769 | Prove trust with stage 4 evidence |
| Assist time saving | $590,394 to $771,233 | Measure in the pilot |
| Model price | $679,488 to $682,139 | Barely matters |

## Adoption roles

```mermaid
flowchart LR
    Sp[Sponsor<br/>owns the result] --> Ow[Product owner<br/>golden set, prompts, knowledge]
    Ow --> Ch[Champions<br/>one per team]
    Ch --> Us[Users]
    Us -- bad answer reported --> Ow
    Co[AI council<br/>policy, risk, approval] --> Sp
    Co --> Ow
```
