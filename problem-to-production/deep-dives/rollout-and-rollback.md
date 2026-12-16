# Deep dive: rollout and rollback

> Used in stages 7 and 8. How to change a running agent, code, prompt, model or permissions, without your
> customers being the test.

## 1. What a release is for an agent

| Part | Example | Why it matters |
|---|---|---|
| Container images, by digest | `agent@sha256:...`, `bank-model@sha256:...` | Same bytes in preprod and production |
| Prompts and tool descriptions | `prompt v12` | A wording change changes behaviour, length and cost |
| Model | `claude-sonnet-5-5`, or a self-hosted model revision | A new model is new behaviour, even in the same family |
| Tool scopes and policy | `transfer.self_service_limit = 1000` | Changes what the agent may do |
| Configuration | limits, routing rules, feature flags | Changes cost and safety |
| Eval suite version | `evals v31` | So you know which tests the release passed |

Give the bundle one version and record it in every trace. "Which version answered this customer?" must
have one answer.

## 2. Release strategies

| Strategy | How | Use it for |
|---|---|---|
| Shadow | New version gets a copy of live traffic; its answers are scored, never shown | Model or prompt changes you can't judge offline; read-only tools only, never actions |
| Canary | A small share of real traffic, rising in steps with automatic gates | Most releases |
| Blue/green | Two full environments, switch traffic at once, switch back at once | Infrastructure changes; fast rollback |
| Feature flag | Code shipped off, turned on for a group | New tools, new journeys, kill switches |
| A/B test | Two versions run side by side to compare outcomes over time | Product questions: which journey resolves more contacts? |

Never shadow-test anything that acts. A shadow agent that calls "transfer" moves money twice.

## 3. Canary gates (lab 8)

Compare the canary with the current version, at each step:

| Check | Rule in lab 8 | Needs much traffic? |
|---|---|---|
| Errors | Roll back if the error rate is more than 0.5 points higher | No: act at once |
| Quality | Roll back if the eval score on sampled turns drops more than 2 points | No: act at once |
| Enough data | Wait until at least 500 requests | |
| Latency | Roll back if p95 is more than 20% higher | Yes |
| Cost | Roll back if cost per task is more than 15% higher | Yes |

Steps of 1%, 5%, 25%, 50%, 100%, with a minimum time at each so slow problems (memory, cost, daily
patterns) have time to show.

## 4. Rollback

- **Rollback is the default** when a gate fails or the numbers are unclear. Discuss afterwards.
- **The same pipeline**, in reverse, with the previous version's digests and prompts. Practise it.
- **Data changes** are the hard part. Use expand and contract: add new fields or tables first, make both
  versions work with them, and remove the old ones only after the new version has been stable for a while.
  Then rolling back the code never breaks the data.
- **Sessions in flight**: a customer halfway through a transfer when you roll back must not lose it or
  confirm it twice. Make actions idempotent (an idempotency key per action) and store the pending state
  outside the agent version.
- **Kill switches** turn off one tool, one journey or the whole agent without a deploy. Send traffic to
  people while you fix it.

## 5. Changes you don't control

- **Enterprise model deprecations**: providers retire model versions on a published schedule. Keep a list
  of every model ID in use, its retirement date, and the date you will have tested the replacement.
- **Provider incidents**: failover to the second path (stage 7); your status page says what customers see.
- **Price changes**: the monthly cost review (stage 8) catches them; prices have tended to fall, which can
  make a bigger model affordable.
- **Serving engine upgrades**: a new vLLM version can bring speed, fixes and security patches, and can also
  change defaults or drop support for something. Treat it as a release: sandbox, evals, preprod load test,
  canary.

## 6. After launch: the improvement loop

```mermaid
flowchart LR
    LIVE[Live traffic] --> SAMPLE[Sample and score turns daily]
    SAMPLE --> FIND[Bad turns, complaints, incidents]
    FIND --> EVAL[New eval cases]
    EVAL --> CHANGE[Prompt, tool, model or policy change]
    CHANGE --> GATE[Eval gate, preprod, canary]
    GATE --> LIVE
```

Blameless [postmortems](../templates/postmortem.md) feed the same loop: every incident leaves behind at
least one new eval case, alert or runbook entry.

## Check yourself

1. Why is a shadow test of an agent with a transfer tool dangerous, and how would you shadow-test it safely?
2. A release adds a database column the old version doesn't know about. How do you keep rollback safe?
3. List the parts of an agent release that must share one version number.
