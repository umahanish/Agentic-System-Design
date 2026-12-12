# Stage 1 visual guide: context engineering

Animated pictures for the projector, then diagrams you can redraw on a whiteboard.

| | |
|---|---|
| ![Context assembly](../assets/context-assembly.svg) | ![Prompt only versus engineered context](../assets/prompt-vs-context.svg) |

## Mind map

```mermaid
mindmap
  root((Context engineering))
    Instructions
      Role and audience
      Grounding rule
      Citation rule
      Output format
    Knowledge
      Chunking
      Ranking BM25 or embeddings
      Source tags
      Minimum score
    Memory
      User facts
      Recent turns
      Summary of older turns
    Budget
      Priorities
      Drop lowest first
      Cost and latency
    Safety
      I don't know
      Redact personal data
      Tag untrusted text
```

## How one answer is built

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant A as Assembler
    participant M as Memory
    participant K as Knowledge base
    participant L as Model
    U->>A: "How long does my VPN access last?"
    A->>M: facts and recent turns
    M-->>A: role = contractor
    A->>K: search("VPN access last contractor")
    K-->>A: 4 ranked chunks with file names
    A->>A: add priorities, drop lowest until within budget
    A->>L: instructions + documents + facts + question
    L-->>U: "Contractors get VPN access for at most 90 days... [vpn-access.md]"
```

## What gets dropped first

```mermaid
flowchart LR
    subgraph keep[Never dropped]
        I[Instructions<br/>priority 100]
        Q[Question<br/>priority 100]
    end
    F[User facts<br/>80] --> D1[Document 1<br/>60] --> D2[Document 2<br/>59] --> D3[Document 3<br/>58] --> D4[Document 4<br/>57] --> R[Recent turns<br/>40] --> S[Summary<br/>30]
    S -. dropped first .-> X((budget))
    R -. then .-> X
    D4 -. then .-> X
```

## Prompt only versus engineered context

```mermaid
flowchart TB
    Q[Question: VPN error 809 at home]
    Q --> P[Prompt only]
    Q --> C[Engineered context]
    P --> PA["Generic advice<br/>no policy, no citation<br/>may be unsafe"]
    C --> R1[Retrieve vpn-access.md]
    R1 --> R2[Rules: answer only from documents, cite]
    R2 --> CA["Switch to SSL fallback in Settings > Connection<br/>[vpn-access.md]"]
    style PA fill:#fde2e2,stroke:#c0392b
    style CA fill:#e3f6e8,stroke:#1e8449
```
