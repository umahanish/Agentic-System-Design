# Stage 8: Production implementation (go-live)

> Goal: release to real customers a little at a time, with automatic checks at every step and a rollback
> that needs no meeting; then keep the agent healthy, cheap and improving after launch day.

| Time | Roles in the room | You need | You leave with |
|---|---|---|---|
| 3 hours of lab; in real life, a launch window and then for ever | Release manager, SRE on call, engineers, support leads, the product owner | A GO decision from stage 7 | A rollout plan with gates, a completed canary, a hypercare plan, a postmortem habit and an improvement loop |

## The story so far

Brightly Bank has a GO. The agent will meet real customers today. Nobody in the room wants a big-bang
launch, and the release manager asks: **what share of customers sees it first, what do we watch, and what
makes us stop?**

## Why this stage exists

On 1 August 2012 Knight Capital, a large US market maker, deployed new trading code incorrectly. The
deployment woke up an old, defective function that had been left in the order router for years. In the
first 45 minutes of trading the router sent more than 4 million orders while trying to fill 212 customer
orders, and the firm lost more than $460 million. (Source: the US SEC, which later fined Knight $12 million.)

No AI was involved, and that is the point: **how you release** can hurt you as much as what you release.
Knight had no automatic stop and no fast, practised way back. An agent release is code, prompts, model
version and tool permissions together. Any one of them can be wrong in production in a way that preprod
didn't show, so you release in small steps, watch the numbers, and let the system roll back on its own.

## Steps

1. **Release in steps** (lab 8): 1%, 5%, 25%, 50%, 100% of traffic, with a minimum number of requests and a
   minimum time at each step. Start with staff and friendly customers if you can.
2. **Version everything together.** A release is images by digest, prompt version, model ID or model
   revision, tool scopes and configuration. One version number for the lot, so "roll back" means one thing.
3. **Gate every step automatically.** Compare the canary with the current version on error rate, p95
   latency, cost per turn, eval score on sampled live turns, and hand-offs to people. Promote, wait or roll
   back by rule, not by meeting.
4. **Run the offline eval gate first.** The release doesn't take 1% of traffic until it passes the full eval
   suite (stage 6).
5. **Make rollback boring.** Rollback is the same pipeline in reverse, tested in preprod, and it is the
   default answer when the numbers are unclear. Use feature flags or the gateway to switch off one tool
   without a deploy. Remove dead flags and dead code: Knight's old function was still there.
6. **Watch the model, not only the servers.** Enterprise model versions get deprecated and replaced:
   track the provider's deprecation dates and treat a model change like a code change, with evals and a
   canary. For self-hosted models, the same for a new vLLM version or a new model revision.
7. **Hypercare.** For the first one to two weeks: extra people on call, a daily review of the dashboards,
   a sample of conversations read by people every day, a fast path from support to the engineers.
8. **Close the loop.** Every incident gets a blameless postmortem with actions and owners. Every bad
   conversation a person finds becomes an eval case. Every month, review cost per resolved contact,
   tokens per turn and the model mix: prices fall and new models arrive, so your stage 2 numbers go out of date.

```mermaid
flowchart LR
    E[Offline eval gate] -->|pass| C1[1%]
    C1 -->|gates ok| C5[5%]
    C5 -->|gates ok| C25[25%]
    C25 -->|gates ok| C50[50%]
    C50 -->|gates ok| C100[100%]
    C1 & C5 & C25 & C50 -->|gate fails| RB[Automatic rollback]
    RB --> PM[Postmortem, new eval case]
    C100 --> H[Hypercare, then the improvement loop]
```

## Deliverables

| Deliverable | Template | Brightly Bank example |
|---|---|---|
| Rollout plan with gates | [rollout-plan.md](../templates/rollout-plan.md) | [worked example](../worked-example/08-go-live.md#rollout-plan) |
| Postmortem | [postmortem.md](../templates/postmortem.md) | [worked example](../worked-example/08-go-live.md#postmortem-canary-rollback) |
| Hypercare and improvement loop | in the rollout plan template | [worked example](../worked-example/08-go-live.md#after-launch) |

## Hands-on: lab 8, a canary that rolls itself back

```bash
cd labs
python3 run_stage.py 8          # prompt v12 against v11, four checks, automatic decision
python3 check.py lab08          # next_step(), canary_decision(), eval_gate(), release_plan()
```

What you will see:

```
  offline eval gate: pass
  check 1: canary   180 requests, p95 2100 ms -> wait
  check 2: canary   900 requests, p95 2150 ms -> promote
  check 3: canary  4200 requests, p95 2200 ms -> promote
  check 4: canary  9000 requests, p95 2900 ms -> rollback: latency

  outcome: rolled back at 25%: latency
```

At 1% the canary had too few requests to judge, so it **waited**. At 25% p95 latency jumped and the canary
**rolled back** without anyone being woken. The postmortem found that the new prompt was 900 tokens
longer: longer prompts mean longer prefill. (This scenario is made up for the lab; the mechanism is real.)

**Try this:** the cost gate in `canary_decision()` allows a 15% rise in cost per task. In `run_stage.py`
(stage 8), pass `max_cost_ratio=1.03` and run again. Which check now rolls back, at what traffic share, and
would you rather catch the 900-token prompt on cost at 5% or on latency at 25%?

## Exit gate (and the start of business as usual)

- [ ] The release went 1% -> 100% through automatic gates, or rolled back by rule
- [ ] One version number covers images, prompts, model, tool scopes and configuration
- [ ] Rollback used at least once (in preprod or in a drill) and took minutes
- [ ] Hypercare plan running, with a named owner and an end date
- [ ] Postmortems are blameless and every action has an owner and a date
- [ ] Bad live conversations flow into the eval suite every week
- [ ] A monthly review of cost, model mix and provider deprecation dates is in the calendar

## Common mistakes

| Mistake | What to do instead |
|---|---|
| Big-bang launch to 100% | Steps, gates, minimum requests per step |
| Watching only errors and latency | Also cost per turn, eval scores on live samples, hand-offs to people |
| "Let's discuss whether to roll back" | Roll back by rule; discuss afterwards |
| Changing the model "because it is the same family" | A model change is a release: evals and a canary |
| Launch day is the finish line | Launch day is the start of the improvement loop |

## Go deeper

- [Rollout and rollback](../deep-dives/rollout-and-rollback.md)
- [Reference: prototype to production](../../00-reference-architecture/01-prototype-to-production.md)
- [Repo deploy kit](../../deploy/README.md): overlays per domain and the CI pipeline
- [Agent Harness Engineering capstone](../../agent-harness-engineering/capstone.md)

## Check yourself

1. Why does the canary wait at 1% instead of promoting straight away?
2. What does "one version number for the release" have to include for an agent?
3. Knight Capital lost more than $460 million in 45 minutes. Which two controls from this stage would have
   limited the damage most?
