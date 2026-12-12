# Stage 3 visual guide: agent development

| | |
|---|---|
| ![Agent loop with approval](../assets/agent-loop-approval.svg) | ![Copilot Studio to code](../assets/studio-to-code.svg) |

## The loop

```mermaid
flowchart TD
    U([User message]) --> T{Matches a topic?}
    T -- yes --> TR[Fixed reply<br/>no model call]
    T -- no --> G{Passes content check?}
    G -- no --> B[Blocked, logged]
    G -- yes --> P[Replace personal data with tokens]
    P --> M[Model reads conversation and tools]
    M --> D{Tool call or answer?}
    D -- answer --> A([Answer to user])
    D -- tool call --> N{Needs approval?}
    N -- no --> X[Run tool in our code]
    N -- yes --> H{Person approves?}
    H -- yes --> X
    H -- no --> R[Return 'declined' as the tool result]
    X --> L[Log to audit]
    R --> L
    L --> M
    style M fill:#efe7fb,stroke:#7d3c98
    style H fill:#fff4d6,stroke:#b9770e
```

## One conversation with an approval

```mermaid
sequenceDiagram
    autonumber
    participant U as User
    participant H as Harness (our code)
    participant M as Model
    participant AP as Approver
    participant IDM as Identity system
    U->>H: "I'm locked out. My employee ID is E-48213."
    H->>H: E-48213 becomes <EMPLOYEE_ID_1>
    H->>M: message + tools
    M-->>H: search_kb("account locked")
    H-->>M: lockout policy passages
    M-->>H: unlock_account(<EMPLOYEE_ID_1>)
    H->>AP: Approve unlock_account?
    AP-->>H: yes
    H->>IDM: unlock E-48213 (real ID, inside our code)
    H-->>M: {"unlocked": "<EMPLOYEE_ID_1>"}
    M-->>U: "Your account is unlocked. Sign in again now."
```

## Autonomy levels

```mermaid
flowchart LR
    L0["Level 0<br/>Answer only"] --> L1["Level 1<br/>Reversible actions<br/>look up, raise ticket"] --> L2["Level 2<br/>Actions with approval<br/>unlock account"] --> L3["Level 3<br/>High impact, no person<br/>usually do not build"]
    style L0 fill:#e3f6e8,stroke:#1e8449
    style L1 fill:#e8f1fb,stroke:#2e86c1
    style L2 fill:#fff4d6,stroke:#b9770e
    style L3 fill:#fde2e2,stroke:#c0392b
```

## Mind map: what makes an agent

```mermaid
mindmap
  root((Agent))
    Instructions
      Role
      When to use each tool
      What never to do
    Knowledge
      Files
      Websites
      Search tool
    Tools
      Clear descriptions
      Strict input schemas
      Least privilege
    Topics
      Trigger phrases
      Fixed dialogs
      Escalation
    Control
      Approvals
      Audit log
      Content checks
      Tokens for personal data
```
