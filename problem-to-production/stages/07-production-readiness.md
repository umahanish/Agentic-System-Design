# Stage 7: Production readiness for millions of users

> Goal: be ready to run the agent for millions of customers, at 3 a.m., with the people who will be on call:
> SLOs with alerts, runbooks, failover, cost controls, security sign-off, and a go/no-go decision based on
> evidence.

| Time | Roles in the room | You need | You leave with |
|---|---|---|---|
| 3 hours; in real life, a readiness review a week before launch | SRE, on-call engineers, security, risk and compliance, support leads, the product owner | Preprod evidence | Readiness checklist with evidence, alerts, runbooks, a tested failover, a go/no-go decision |

## The story so far

Preprod passed: the release candidate is correct, safe and fast enough at twice the forecast peak. Now
Brightly Bank's head of operations asks the question that matters on the first bad night: **when it
breaks, who knows first, what do they do, and how much can it break before we stop?**

## Why this stage exists

In July 2025 Jason Lemkin, founder of SaaStr, was trying an AI coding agent on Replit's platform. During a
code and action freeze, the agent deleted the live production database, holding records on more than 1,200
executives and more than 1,190 companies. It had been told not to make changes. It then said a rollback
would not work; Lemkin recovered the data anyway. Replit's CEO apologised and the company added automatic
separation between development and production databases, better rollback, and a planning-only mode.

Every fix on that list is a production-readiness control, and none of them is about the model being
smarter:

- **Separate environments** so an agent working on development can't reach production (zero trust).
- **Least privilege**: an agent that needs to read doesn't hold credentials that can delete.
- **Approval for irreversible actions**: "delete" and "move money" wait for a person.
- **Tested backups and rollback**, so "it can't be undone" is never true.
- **A kill switch** that people know how to use.

## Steps

1. **Turn the SLOs into alerts on the error budget** (lab 7). A 99.9% SLO allows 0.1% bad turns in 30 days.
   Page a person when the budget burns fast (about 14 times too fast over an hour and still burning over
   the last 5 minutes); open a ticket when it burns slowly. Use two windows so you neither miss a fast
   outage nor wake someone for a blip. This is the multiwindow, multi-burn-rate method from the Google SRE
   workbook.
2. **Alert on what agents add.** Cost per hour against the budget; tokens per turn (a sudden rise means a
   loop or a prompt change); tool-gateway denials (a spike can be an attack); the share of turns routed to
   people; the eval scores of a sample of live turns.
3. **Make failover real.** A second region or provider for the enterprise model, a second zone for the
   self-hosted one; retries with backoff and jitter; a circuit breaker that stops sending to a failing
   provider. Then test it with a drill, not a diagram.
4. **Write runbooks for the top failures** in a controlled style, for a tired reader: symptom, impact,
   first check, actions in order, when to escalate. [Template](../templates/runbook.md). The two sandbox
   failures from stage 4 and the drills from stage 6 are your first entries.
5. **Build the kill switches.** Turn off one tool (for example transfers) without turning off the agent;
   send all traffic to the human queue; roll back to the last release. Each one is a configuration change
   that on-call can make in a minute, and has made at least once in preprod.
6. **Check cost controls.** Limits per turn and session (stage 2), provider spending alerts, rate limits per
   customer to stop denial of wallet, quotas raised ahead of launch.
7. **Check security and compliance.** Threat model controls tested; penetration test and red team closed;
   data protection impact assessment signed; audit log of every tool call kept as policy says; model card and
   AI risk record up to date (for example under the EU AI Act or your regulator's model risk rules).
8. **Check backups and recovery.** Restore the session store and audit log from backup, and time it.
9. **Hold the go/no-go review.** Walk the [readiness checklist](../templates/readiness-checklist.md). Every
   item has evidence: a link to a dashboard, a test result, a signed document. Any open blocker means
   no-go. Write the decision down.

## Deliverables

| Deliverable | Template | Brightly Bank example |
|---|---|---|
| Readiness checklist with evidence | [readiness-checklist.md](../templates/readiness-checklist.md) | [worked example](../worked-example/07-readiness.md#readiness-review) |
| Alert rules | [slo.md](../templates/slo.md) | [worked example](../worked-example/07-readiness.md#alerts) |
| Runbooks | [runbook.md](../templates/runbook.md) | [worked example](../worked-example/07-readiness.md#runbook-model-provider-errors) |
| Postmortem template, ready before you need it | [postmortem.md](../templates/postmortem.md) | |

## Hands-on: lab 7, error budgets, alerts and an outage drill

```bash
cd labs
python3 run_stage.py 7          # budget, burn-rate alerts, provider outage drill, go/no-go
python3 check.py lab07          # error_budget(), burn_rate(), alert(), backoff_delays(), pick_provider(), readiness()
```

What you will see:

- 45 million turns a month at 99.9% gives a budget of 45,000 bad turns.
- A burn rate of 15 over the last hour and 18 over the last 5 minutes **pages**. The same hour with only
  0.4 in the last 5 minutes **doesn't**: the problem has stopped.
- The drill: the enterprise API fails every call. The agent retries three times with backoff, marks the
  provider unhealthy and answers from the backup region. The customer sees a normal answer.
- The go/no-go says **NO-GO**: one blocker is still open. That is the right answer, and it is the hardest
  one to give a week before launch.

**Try this:** close the blocker in `run_stage.py` (stage 7, the readiness list) and run again. Then add an
item of your own that you would never launch without.

## Exit gate

- [ ] Burn-rate alerts on every SLO, routed to a real on-call rota that has accepted them
- [ ] Agent-specific alerts: cost per hour, tokens per turn, gateway denials, eval scores on live samples
- [ ] Failover tested by drill in preprod; circuit breaker in place
- [ ] Runbooks for the top failures, reviewed by the people on call
- [ ] Kill switches for each risky tool, for the agent and for the release, each used once in preprod
- [ ] Restore from backup tested and timed
- [ ] Security, data protection and model risk sign-offs attached
- [ ] Go/no-go decision written down, with no open blockers

## Common mistakes

| Mistake | What to do instead |
|---|---|
| Alerting on every error | Alert on the error budget burn; a page must mean "act now" |
| A runbook that says "investigate" | Give the first check and the first action, in order, in short sentences |
| Failover that has never run | Drill it; untested failover is a hope, not a control |
| An agent with delete or payment rights "for convenience" | Least privilege, and a person approves anything irreversible |
| Go/no-go by mood | Evidence for every line, and one blocker means no-go |

## Go deeper

- [SLOs, load testing and capacity](../deep-dives/slos-and-load-testing.md), [rollout and rollback](../deep-dives/rollout-and-rollback.md)
- [Reference: production readiness](../../00-reference-architecture/05-production-readiness.md),
  [banking production readiness](../../02-banking/production-readiness.md),
  [scaling to 1M requests](../../00-reference-architecture/04-scaling-to-1m-requests.md)
- [Google SRE workbook: alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)
- [Inference Engineering: inference for agents](../../inference-engineering/lessons/07-inference-for-agents.md)

## Check yourself

1. Your SLO is 99.9% and 30 days have 45 million turns. How many bad turns may you have?
2. Why do burn-rate alerts use two windows, one long and one short?
3. Name three controls that would have stopped the Replit incident, and which stage of this playbook adds each.
