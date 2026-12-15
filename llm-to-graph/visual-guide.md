# Visual guide

Each animated picture has a text equivalent below it. The animations are optional: the tables and Mermaid
diagrams carry the same information (see [Accessibility](../ACCESSIBILITY.md)). Regenerate the pictures with
`python3 llm-to-graph/tools/gen_visuals.py` from the repository root.

## The ladder

![From LLM to graph](assets/llm-to-graph.svg)

```mermaid
flowchart LR
    L["1. LLM<br/>one call, text only"] -->|"+ instructions, examples, documents"| P["2. Prompt"]
    P -->|"+ tools; the model picks each step"| A["3. Agent"]
    A -->|"+ checker, feedback, retries"| O["4. Loop"]
    A -->|"+ fixed nodes and edges in code"| G["5. Graph"]
    O -.->|"a loop can live inside a node"| G
```

Loop and graph are drawn as two branches on purpose: a loop answers "the result can be checked", a graph
answers "the steps are known or a policy must hold".

## The helpdesk graph from the lab

![The helpdesk graph](assets/helpdesk-graph.svg)

```mermaid
flowchart TD
    T["Ticket"] --> C["Classify<br/>(model node, fixed labels)"]
    C -->|"known label"| K["Look up article"]
    C -->|"known label"| U["Look up account"]
    C -->|"unknown"| H1["Person handles it"]
    K --> D["Decide action<br/>(rule in code)"]
    U --> D
    D --> R["Draft reply<br/>(model node)"]
    R --> V{"Validate<br/>(code)"}
    V -->|"mismatch, once"| R
    V -->|"ok"| G{"Privileged?"}
    G -->|"yes"| H2["Person approves"]
    G -->|"no"| X["Run action and log"]
```

## The tradeoffs

![Every step up is a tradeoff](assets/tradeoffs.svg)

| | LLM | Prompt | Agent | Loop | Graph |
|---|---|---|---|---|---|
| Correct | 0% | 63% | 77% | 96% | 88% |
| $ per 1,000 tickets | 2.16 | 5.84 | 17.70 | 24.20 | 2.81 |
| p95 latency (s) | 3.4 | 3.8 | 15.9 | 29.2 | 3.6 |
| Repeatable path | 100% | 100% | 42% | 38% | 91% |

Numbers from `python3 labs/lab_ladder.py` (mock model, 15 tickets x 20 runs, Claude Sonnet 5.5 prices).
