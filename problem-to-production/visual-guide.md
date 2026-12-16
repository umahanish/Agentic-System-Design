# Visual guide

Each animated picture has a text equivalent below it. The animations are optional: the tables and Mermaid
diagrams carry the same information (see [Accessibility](../ACCESSIBILITY.md)). Regenerate the pictures with
`python3 problem-to-production/tools/gen_visuals.py` from the repository root.

For one picture per phase, in the style of the bank agent demo, with student and trainer notes, see
[the visual journey](visual-journey/README.md).

## The eight stages

![From problem to production](assets/stage-map.svg)

```mermaid
flowchart LR
    S1["1. Requirements<br/>problem, EARS, never list"] --> S2["2. Planning<br/>token costs, model strategy, evals"]
    S2 --> S3["3. Design<br/>ADRs, threat model, capacity"]
    S3 --> S4["4. Sandbox<br/>Docker, vLLM, smoke test"]
    S4 --> S5["5. Development<br/>gateway, routing, evals in CI"]
    S5 --> S6["6. Preprod<br/>load test, red team"]
    S6 --> S7["7. Readiness<br/>SLO alerts, runbooks, go/no-go"]
    S7 --> S8["8. Go-live<br/>canary, rollback, improve"]
    S8 -.->|"incidents become eval cases"| S5
```

Each arrow is an exit gate: the next stage starts only when the gate's checklist has evidence.

## The model supply chain

![The model supply chain](assets/model-supply.svg)

| Step | Question it answers |
|---|---|
| Choose | May we use it, and is it good enough on our evals? |
| Pin and mirror | Which exact bytes, and where do we keep them? |
| Scan | Can loading it run code? |
| Evaluate | Does this exact build, with this quantisation, pass? |
| Build | Which serving engine version runs it? |
| Sign | Who built it, from what? |
| Deploy by digest | Is production running exactly what we tested? |

## Zero trust in one turn

![Zero trust in one turn](assets/zero-trust-turn.svg)

| Step | What happens |
|---|---|
| Sign in | The customer signs in with MFA; the token names the customer and the service it is for |
| Exchange | The agent gets a 5-minute token for the tools with narrow scopes |
| Propose | The model suggests a tool call |
| Gateway | Audience, scope, limits and step-up age are checked; anything not allowed is denied |
| Person | A one-time code from the customer, or a colleague's approval for large amounts |
| Tool | Runs as the customer, ID from the token, over mutual TLS |
| Audit | Who, what, for whom and why are logged |

The sequence diagram in the [zero trust deep dive](deep-dives/zero-trust.md) shows the same turn.

## A canary that rolls itself back

![A canary that rolls itself back](assets/canary-rollout.svg)

| Step | What happens in lab 8 |
|---|---|
| Eval gate | All offline suites pass |
| 1% | 180 requests: too few to judge latency, so it waits |
| 5% | p95 close to the current version: promote |
| 25% | p95 38% higher: automatic rollback |
| Postmortem | The prompt grew by 900 tokens; add a prompt-size check and a tighter cost gate |
| 100% | The fixed release goes out; hypercare and the improvement loop follow |
