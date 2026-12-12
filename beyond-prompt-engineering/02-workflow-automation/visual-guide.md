# Stage 2 visual guide: workflow automation

| | |
|---|---|
| ![Ticket triage workflow](../assets/ticket-workflow.svg) | ![Workflow or agent](../assets/workflow-vs-agent.svg) |

## The workflow, node by node

```mermaid
flowchart LR
    W([Webhook: new ticket]) --> R[Redact PII<br/>code]
    R --> C{{Classify<br/>rules or Claude}}
    C --> D[Decide route<br/>code]
    D --> S{Switch}
    S -- P1 --> P[Page on-call]
    S -- security --> SOC[Notify SOC]
    S -- else --> Q[Queue for team]
    P --> O([Respond])
    SOC --> O
    Q --> O
    style C fill:#efe7fb,stroke:#7d3c98
    style R fill:#e8f1fb,stroke:#2e86c1
    style D fill:#e8f1fb,stroke:#2e86c1
```

Purple is the only AI step. Blue steps are deterministic code.

## What happens to personal data

```mermaid
sequenceDiagram
    participant T as Ticket
    participant R as Redact PII
    participant AI as Classifier
    participant L as Log and actions
    T->>R: "...call me on +1 555 0100"
    R->>R: find PHONE, replace with <PHONE_1>
    R->>AI: "...call me on <PHONE_1>"
    AI-->>R: {"category":"network","priority":"P3"}
    R->>L: redacted text + pii_found: ["PHONE"]
    Note over AI,L: The model and the logs never see the number
```

## Failure handling

```mermaid
stateDiagram-v2
    [*] --> Received
    Received --> Redacted
    Redacted --> Classifying
    Classifying --> Routed: valid JSON
    Classifying --> Retrying: timeout or 5xx
    Retrying --> Classifying: backoff
    Retrying --> RulesFallback: retries used up
    RulesFallback --> Routed
    Classifying --> DeadLetter: invalid JSON twice
    Routed --> [*]
    DeadLetter --> [*]: alert a person
```

## Workflow or agent?

```mermaid
flowchart TD
    A[New automation idea] --> B{Can you draw every step<br/>before it runs?}
    B -- yes --> C{Is a wrong step expensive<br/>or hard to undo?}
    C -- yes --> W1[Workflow, AI only classifies or drafts]
    C -- no --> W2[Workflow with an AI step]
    B -- no --> D{Does the path depend on<br/>a conversation or what it finds?}
    D -- yes --> AG[Agent with tools and approvals: stage 3]
    D -- no --> W2
```
