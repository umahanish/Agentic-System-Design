# Bank 6: Observability, incidents and operations

Scenarios about running agents in production: seeing what they do, noticing when they get worse,
releasing changes safely, and leading an incident. "Everything is a trace" is the principle.

### OB-01: A complaint about a conversation three days ago
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A customer complains that the assistant gave them wrong advice on Monday. It is Thursday.
> Your logs have the final answer only. Design the tracing so you can always answer "what happened and
> why" for any conversation.

**What the interviewer is testing:** what an agent trace must contain, and how to keep it useful and
safe.

**Model answer**

1. **One trace per conversation turn,** with spans for each step: guardrail checks, cache lookup,
   router decision, every model call, every tool call, approvals and the output checks.
2. **Each model span records:** model ID and version, prompt template version, the assembled input (or
   a hash plus a redacted copy), output, stop reason, input, cached and output tokens, latency (time to
   first token and total), and cost.
3. **Each tool span records:** tool name and version, arguments, result summary, status, latency, and
   the identity used.
4. **Context:** user and tenant IDs (pseudonymised), session ID, feature flags, the retrieved document IDs
   and versions, and the release version of the whole agent.
5. **Use a standard.** OpenTelemetry spans and the GenAI semantic conventions let you send traces to
   any backend.
6. **Privacy and retention.** Redact personal data before storage, restrict access, and set retention by
   data class. Keep enough to replay the turn in a sandbox.
7. **Use it.** Link the complaint to the trace ID shown in the support tool, replay it, and add it to the
   eval set if it was a real failure.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Traces every step with versions of prompts, models and documents | Logs only the final answer |
| Records tokens, cost and latency per span | Has no cost per conversation |
| Uses OpenTelemetry for portability | Builds a custom log format |
| Redacts personal data and sets retention | Stores raw conversations forever |

**Follow-ups**

- Traces are 30 times bigger than normal API logs. How do you control storage cost?
- How do you replay a turn when the tool data has changed since?
- Who is allowed to read traces?

**Go deeper:** [Observability](../../00-reference-architecture/02-component-lld.md#18-observability) ·
[Observability in production harness design](../../agent-harness-engineering/03-production-harness-design.md#8-observability)

### OB-02: It got worse and nobody changed anything
**Role:** Architect, FDE · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** Over two weeks, the hand-off rate of your assistant rose from 12% to 19%. There were no
> deployments. The team insists "nothing changed". What could have changed, and how would you find out?

**What the interviewer is testing:** drift detection across model, data, users and dependencies.

**Model answer**

1. **List what can change without a deployment:**
   - the **model** behind an alias that is not pinned;
   - the **knowledge** (documents edited, an index rebuild, a source connector failing silently);
   - the **users** (a marketing campaign, a new product, a seasonal topic, a new channel);
   - the **tools** (an API changed its response format or got slower and now times out);
   - **configuration** (feature flags, rate limits, cache settings).
2. **Segment the metric.** Break the hand-off rate down by intent, channel, language, tool used and
   model version. Drift usually sits in one segment.
3. **Compare inputs.** Intent mix this week versus last month; retrieval scores and empty-result rate;
   tool error and timeout rates.
4. **Read samples.** Fifty recent hand-offs, grouped by reason.
5. **Prevent next time.** Pin model versions; monitor index freshness and connector health; run a small
   eval suite against production every night; alert on segment-level changes, not just the total.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Lists model, data, users, tools and config as drift sources | Assumes the model "got worse" |
| Segments the metric to find where it moved | Looks at the overall average only |
| Checks dependency health and retrieval quality | Retrains or re-prompts blindly |
| Adds nightly production evals and pinned versions | Waits for the next complaint |

**Follow-ups**

- How would you detect a change in the intent mix automatically?
- A connector has been failing silently for 10 days. Which alert should have fired?
- How do you tell a seasonal change from a real problem?

**Go deeper:** [Observability, evals, audit, cost](../../00-reference-architecture/README.md#4-building-blocks-in-the-order-a-request-meets-them)

### OB-03: SLOs for an agent
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** Leadership asks for "99.9% uptime" on the new agent. You think uptime is the wrong
> measure. Propose SLOs and alerting that would actually protect users.

**What the interviewer is testing:** SLI, SLO and error budget thinking applied to an agent, including
quality.

**Model answer**

1. **Pick indicators users feel.**
   - **Availability:** share of turns that return a valid answer or a correct hand-off (not an error).
   - **Latency:** time to first token or first useful output at p95, and full-task time at p95.
   - **Quality:** share of sampled turns passing automated checks (grounded, policy-compliant), and
     task success for the main intents.
   - **Safety:** count of critical violations, with a target of zero and a page on any.
2. **Set targets from data and the business,** for example 99.5% of turns valid, p95 time to first token
   under 2 seconds, 95% task success on the nightly sample.
3. **Error budgets.** 99.5% over 30 days allows 0.5% bad turns. Spend it on releases; when it is gone,
   freeze risky changes.
4. **Alert on burn rate,** not on single errors. The Google SRE workbook's multi-window approach pages
   when the budget burns fast (for example 14.4 times the sustainable rate over an hour) and opens a
   ticket for slow burns.
5. **Include dependencies.** The model provider and key tools have their own SLOs; your SLO cannot be
   better than theirs without fallbacks.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Defines user-facing SLIs including quality and safety | Uses server uptime only |
| Explains error budgets and what happens when one is spent | Promises 100% |
| Alerts on burn rate with multiple windows | Pages on every error |
| Accounts for provider and tool dependencies | Ignores what the agent depends on |

**Follow-ups**

- How do you measure quality as an SLI without a human reviewing every turn?
- Your provider's SLO is 99.9%. Can yours be 99.95%? How?
- Who owns the SLO when the agent spans three teams?

**Go deeper:** [SLI, SLO, error budget](../../problem-to-production/deep-dives/slos-and-load-testing.md#1-sli-slo-error-budget) ·
[Alerting on the error budget](../../problem-to-production/deep-dives/slos-and-load-testing.md#5-alerting-on-the-error-budget) ·
[SLO template](../../problem-to-production/templates/slo.md)

### OB-04: Wrong information to 3,000 customers
**Role:** Architect, FDE · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** At 10:05 a monitoring alert shows the assistant has been telling customers since 08:30
> that a service fee has been waived. It has not. About 3,000 customers received the message. You are
> the incident lead. Walk through the next two hours and the week after.

**What the interviewer is testing:** incident leadership: contain, communicate, correct, and learn
without blame.

**Model answer**

1. **Contain first (minutes).** Use the kill switch or feature flag to stop the wrong answer: disable
   the affected intent or route it to people, or roll back the last change. Do not wait for the root
   cause to stop the harm.
2. **Organise.** Declare the incident, name roles (incident lead, communications, technical lead,
   scribe), open a channel, and start a timeline.
3. **Size the impact** from traces: which customers, which conversations, what exactly was said, and
   whether anyone acted on it.
4. **Communicate.** Inform leadership, customer service and legal early. Agree with the business whether
   to honour the statement (often the cheapest and fairest choice) and draft a correction to affected
   customers.
5. **Find the cause.** Recent changes (a prompt, a document, a model version, a cache entry). A common
   cause is a draft policy indexed by mistake or a cached answer from a test.
6. **The week after.** A blameless postmortem: timeline, causes, why detection took 95 minutes, and
   actions with owners (a freshness check on policy documents, an eval case, an alert on new money
   claims, cache controls).

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Stops the harm before finding the cause | Debugs while the bot keeps talking |
| Uses traces to list exactly who was affected | Estimates impact from averages |
| Involves legal and customer service early | Keeps it inside engineering |
| Runs a blameless postmortem with owned actions | Blames the person who changed the document |

**Follow-ups**

- Would you honour the waived fee? Who decides?
- What would have detected this in 5 minutes instead of 95?
- How do you write the message to affected customers?

**Go deeper:** [Postmortem template](../../problem-to-production/templates/postmortem.md) ·
[Runbook template](../../problem-to-production/templates/runbook.md)

### OB-05: Shipping a prompt change safely
**Role:** Architect · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** You have a new system prompt that improves answers by 4 points on the eval suite. The
> assistant serves 2 million users. Describe how you release it.

**What the interviewer is testing:** progressive delivery for non-code changes, with automatic gates.

**Model answer**

1. **A prompt change is a release.** It goes through a pull request, the eval gate, a version number,
   and the same pipeline as code.
2. **Shadow first** if the risk is high: run the new prompt on copied traffic without showing users, and
   compare outputs, cost and checks.
3. **Canary.** Route 1%, then 5%, 25%, 50%, 100% of traffic, with a minimum time at each step.
   Assign users consistently (by user ID) so one person does not flip between versions.
4. **Automatic gates at each step:** error rate, latency, cost per turn, guardrail violations, hand-off
   rate, and thumbs-down rate, compared with the control group. Any breach rolls back automatically.
5. **Rollback is one switch,** because the old prompt version is still deployed and selected by a flag.
6. **Watch after 100%** for a day; keep the old version available for a week.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Treats a prompt as a versioned release | Edits the prompt in a console |
| Uses shadow and staged canary steps | Releases to everyone because evals passed |
| Has automatic rollback on metrics | Watches dashboards by hand |
| Keeps users on one version consistently | Random per request |

**Follow-ups**

- The canary group is too small to show a quality difference. What do you do?
- How do you release a change to a tool's description?
- What if the change only matters for one customer segment?

**Go deeper:** [Release strategies](../../problem-to-production/deep-dives/rollout-and-rollback.md#2-release-strategies) ·
[Stage 8: go-live](../../problem-to-production/stages/08-go-live.md)

### OB-06: The CRM is down and the agent keeps trying
**Role:** FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** At a client site, their CRM API slows down to 30-second responses, then fails. The
> agent keeps calling it, conversations hang, and the CRM team asks you to stop "hammering" them. What
> do you do now, and what do you change?

**What the interviewer is testing:** resilience patterns around tools, and working with the client's
teams during an incident.

**Model answer**

1. **Now.** Turn off or throttle the CRM tool with a flag; switch the agent to a degraded mode that tells
   users it cannot see their account right now and offers a call back or a ticket. Tell the CRM team what
   you did.
2. **Timeouts.** Every tool call gets a short timeout matched to the user experience (for example 3
   seconds), not the library default.
3. **Circuit breaker.** After repeated failures, stop calling the tool for a cooldown period and use the
   degraded path; test with a single call before reopening.
4. **Retries with care.** Retry only idempotent reads, with backoff and jitter, and with a retry budget
   so retries cannot multiply load.
5. **Bulkheads.** Limit concurrent calls per tool so one slow dependency cannot use all worker capacity.
6. **Agree an SLO and contact path** with the CRM team, and add the tool's health to your dashboard.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Stops the load and degrades gracefully at once | Waits for the CRM to recover |
| Uses timeouts, circuit breakers and retry budgets | Raises the timeout |
| Limits concurrency per tool | Lets one tool block all workers |
| Communicates and agrees SLOs with the client team | Blames the CRM team |

**Follow-ups**

- What should the agent tell the user, word for word?
- How would you test the circuit breaker before the next outage?
- Could a cache of recent account data help? What are the risks?

**Go deeper:** [Failover and degradation](../../00-reference-architecture/04-scaling-to-1m-requests.md#7-failover-and-degradation)

### OB-07: A cost spike at 2 a.m.
**Role:** Architect · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** Your multi-tenant agent platform's spend alert fires at 2 a.m. One tenant's usage is 40
> times normal: thousands of very long conversations from a few accounts. Is it an attack, a bug or
> real demand? How do you respond and what controls should exist?

**What the interviewer is testing:** cost as a security and reliability concern ("denial of wallet").

**Model answer**

1. **Look at the traces.** Few accounts, very long inputs, repetitive content, unusual hours: likely
   abuse (someone using your agent as a free model) or a client integration stuck in a loop. Real demand
   looks like many users.
2. **Contain.** Apply the tenant's budget cap or throttle the suspicious accounts. Do not take down the
   whole platform.
3. **Controls that should exist:**
   - per-user, per-tenant and global **token budgets** with hard caps and soft alerts;
   - **input size limits** and step budgets per conversation;
   - **anomaly alerts** on cost per tenant per hour against its own baseline;
   - **authentication and bot protection** on public entry points;
   - contract terms on fair use.
4. **Follow up** with the tenant in the morning; if it was a loop in their integration, help them fix it
   and decide who pays.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Uses traces to tell abuse from bugs and demand | Assumes an attack |
| Contains at the tenant or account level | Shuts down the platform |
| Has budgets, input limits and anomaly alerts per tenant | Only a monthly bill alert |
| Covers fair use in contracts | Treats cost as finance's problem |

**Follow-ups**

- How do you set budgets for a new tenant with no history?
- Should the agent tell the user when they hit a budget?
- How does this map to the OWASP "unbounded consumption" risk?

**Go deeper:** [API rate limits and token budgets](../../00-reference-architecture/05-production-readiness.md#2-api-rate-limits-and-token-budgets)
