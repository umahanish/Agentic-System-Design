# Brightly Bank, stage 7: production readiness

## Alerts

| Alert | Condition | Severity |
|---|---|---|
| Availability fast burn | Burn rate over 14.4 for 1 h and 5 min | Page |
| Availability slow burn | Over 6 for 6 h and 30 min | Page |
| Availability budget trend | Over 1 for 3 days and 6 h | Ticket |
| Cost per hour | Over 150% of the hourly budget for 15 min | Page |
| Tokens per turn | p95 up 30% in an hour | Ticket |
| Gateway denials | Over 50 a minute | Page (possible attack) |
| Failover active | More than 10 minutes on the backup region | Ticket |
| Tokens-per-minute headroom | Over 70% of the provider limit | Ticket |

## Runbook: model provider errors

| Field | Value |
|---|---|
| Alert | Availability fast burn, with provider errors above 5% |
| Severity | Page |
| Last tested | Drill D-02 in preprod |

**Impact.** Customers wait longer or get the degraded answer. The availability SLO burns.

**First check (2 minutes).**

1. Open the "Model providers" dashboard.
2. Check the error rate per provider and region.
3. If only the primary region fails, go to Action A. If both fail, go to Action B.

**Action A: primary region fails.**

1. Check that the circuit breaker is open for the primary region.
2. Check that traffic goes to the backup region.
3. If traffic does not move in 5 minutes, set the flag `model.force_backup` to `true`.
4. Post in the incident channel. Check the provider's status page.

**Action B: both regions fail.**

1. Set the flag `agent.degraded_mode` to `true`. The agent then answers balances and transactions from
   tools only and offers a person for everything else.
2. Tell the contact-centre lead to expect more chats.
3. Escalate to the engineering lead.

## Readiness review

From the [readiness checklist](../templates/readiness-checklist.md), one week before launch:

| # | Item | Evidence | Done |
|---|---|---|---|
| 1-8 | Quality, safety, security, data | Eval report RC-7, red-team report, DPIA signed | Yes |
| 9 | Load test at 2x forecast peak | Report L-2x | **No: booked for Thursday** |
| 10-20 | Capacity, reliability, operations, cost, governance, support, rollout | Links in the review page | Yes |

**Decision: NO-GO** until item 9 has evidence. The load test ran on Thursday and passed; the review on
Friday gave **GO**. This is the same decision lab 7 prints.
