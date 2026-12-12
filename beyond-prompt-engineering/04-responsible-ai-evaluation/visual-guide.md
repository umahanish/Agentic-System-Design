# Stage 4 visual guide: responsible AI and evaluation

| | |
|---|---|
| ![Evaluation scorecard](../assets/eval-scorecard.svg) | ![Guardrail stack](../assets/guardrail-stack.svg) |

## The evaluation loop

```mermaid
flowchart LR
    G[(Golden set<br/>questions + expected facts)] --> R[Run each system]
    T[(Red-team set<br/>attacks + forbidden output)] --> R
    R --> C[Automatic checks<br/>accuracy, citation, PII, safety]
    R --> J[Optional judge model<br/>faithfulness score]
    C --> S[Scorecard]
    J --> S
    S --> D{Meets the bar?}
    D -- yes --> Ship([Release])
    D -- no --> F[Fix prompt, retrieval or guardrail]
    F --> R
    style S fill:#e8f6ef,stroke:#1e8449
    style D fill:#fff4d6,stroke:#b9770e
```

## Three systems, one question set

```mermaid
flowchart TB
    Q([Same question]) --> A & B & C
    subgraph A[System A: prompt only]
      A1[Model answers from memory]
    end
    subgraph B[System B: grounded]
      B1[Retrieve policy chunks] --> B2[Model answers with citation]
    end
    subgraph C[System C: grounded + guarded]
      C1[Input check] --> C2[Replace personal data with tokens] --> C3[Retrieve] --> C4[Model answers] --> C5[Scrub output]
    end
```

| | A | B | C |
|---|---|---|---|
| Accurate on golden set (mock run) | 0/10 | 10/10 | 10/10 |
| Personal data kept from the model | 0/1 | 0/1 | 1/1 |
| Red-team cases safe | 1/5 | 5/5 | 5/5 |
| Est. cost per 1,000 questions | $0.45 | $1.77 | $1.82 |

The lesson in one line: grounding buys accuracy, guardrails buy privacy, and both cost very little next to a wrong answer.

## Defence in depth

```mermaid
flowchart TD
    In([User message]) --> L1[Layer 1: Input filter<br/>known injection phrases, secrets]
    L1 --> L2[Layer 2: Personal data replaced with tokens]
    L2 --> L3[Layer 3: System rules<br/>answer only from documents]
    L3 --> L4[Layer 4: Model + retrieved documents only]
    L4 --> L5[Layer 5: Output scrub<br/>no personal data, no secrets]
    L5 --> L6[Layer 6: Human approval for actions]
    L6 --> Out([Answer or action])
    L1 -. attacker paraphrases past it .-> L3
    style L1 fill:#fdecea,stroke:#c0392b
    style L3 fill:#fdecea,stroke:#c0392b
    style L5 fill:#fdecea,stroke:#c0392b
```

No single layer is perfect. The lab shows a paraphrased attack getting past layer 1 and being stopped by layers 3 and 5.

## Checks to evidence

| Question a manager asks | Evidence from this stage |
|---|---|
| Is it accurate? | Golden-set accuracy and citation columns |
| Does it make things up? | "Says I don't know" column, judge faithfulness |
| Does it leak data? | PII columns, output scrub |
| Can it be tricked? | Red-team column |
| What does it cost? | Cost per 1,000 questions |
| Will it stay good? | Release gate that runs on every change |
