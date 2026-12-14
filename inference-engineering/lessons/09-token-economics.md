# Lesson 9: Token economics

> **Goal:** connect the token to the business. Say what a task is worth, forecast how many tokens you need and how fast, price each supply plan, and check the margin your price leaves.

![Token economics](../assets/token-economics.svg)

## The idea in one minute

Lessons 1 to 8 make tokens faster and cheaper. That is half of the story. A product that serves cheap tokens can still lose money, and a product that serves expensive tokens can still pay well. Four questions decide it:

| Pillar | The question | Who answers it |
|---|---|---|
| **Utility** | What is one task worth to the user, and how does that change by use case? | Product owner, with evals |
| **Demand** | How many tokens a day, and how many per second at the busiest hour? | Product and platform teams |
| **Supply** | What does each token cost to make, and is there enough capacity when traffic peaks? | Platform team (lessons 1 to 8) |
| **Monetization** | What do users pay, and what margin is left after the tokens? | Product owner and finance |

The four pillars connect in one loop. Your product gives users value (utility) and asks the token supply for tokens (demand). The supply sends tokens back at a cost (supply), and users pay for the results (monetization).

```mermaid
flowchart LR
    U[Users] -- "4 Monetization:<br/>revenue and margin" --> P[Your AI product]
    P -- "1 Utility:<br/>value per task" --> U
    P -- "2 Demand:<br/>tokens a day, peak rate" --> S[Token supply:<br/>Claude API or your GPUs]
    S -- "3 Supply:<br/>availability and cost" --> P
```

The four-pillar framing comes from an NVIDIA training course introduction. The explanations, numbers, pictures and lab in this lesson are this module's own.

## Where this module already covers each pillar

| Pillar | Already in this module | New in this lesson |
|---|---|---|
| Utility | Lesson 6: compare cost only between options that pass your evals. Lesson 8: count facts kept, not only tokens | Value per task and per million tokens, by use case; pick the model by value after token cost |
| Demand | Lesson 5: the knee and goodput. Lesson 7: calls per second from tasks a day and the peak ratio | A forecast from users × sessions × tasks × tokens, retries, growth, and the peak tokens per minute |
| Supply | Lessons 1 to 4 (prefill, decode, KV cache, batching, speed-ups), lesson 6 (API vs self-hosted, utilization), lesson 7 (caching for agents), lesson 8 (fewer output tokens) | One blended cost per million tokens for a whole product, and self-hosting with a spare replica for availability |
| Monetization | Not covered before | Revenue, gross margin, margin by user segment, break-even tasks per seat, price per task |

## The running example

An IT service desk assistant, sold per seat to customer companies. It has four use cases. Every value and usage number here is an **example input** in `labs/infer/economics.py`: replace it with your own.

| Use case | Calls | Tokens per task | Success rate (from evals) | Value of one success |
|---|---|---|---|---|
| FAQ answer | 1 | 2,650 | 85% on Haiku 5.5 | $2.00 (4 minutes of a support person) |
| Ticket triage | 1 | 3,680 | 95% on Haiku 5.5 | $0.75 |
| Troubleshooting agent | 8 | 93,000 | 60% on Sonnet 5.5 | $12.00 (24 minutes of an engineer) |
| Nightly report | 1 | 23,500 | 95% on Sonnet 5.5 | $25.00 |

## Pillar 1: utility

A token has no value by itself. A **task** has value, and only when it succeeds:

```
value per task = success rate × value of one successful task
value per million tokens = value per task ÷ tokens per task × 1,000,000
```

| Use case | Value per task | Value per million tokens | Token cost per task |
|---|---|---|---|
| FAQ answer | $1.70 | $642 | $0.0002 |
| Ticket triage | $0.71 | $194 | $0.0001 |
| Troubleshooting agent | $7.20 | $77 | $0.049 |
| Nightly report | $23.75 | $1,011 | $0.055 |

What this shows:

- **Value per token varies more than 10× by use case.** The agent uses 35 times the tokens of a FAQ answer, so each of its tokens is worth less. Value per million tokens is the ceiling: the most a use case could pay for tokens and still break even for the user.
- **Pick the model by value after token cost, not by price.** For the agent, Haiku 5.5 is 17 times cheaper per task, but its success rate on the evals is 25%. Its net value is $3.00 per task against $7.15 on Sonnet 5.5. For the FAQ, both models succeed 85% of the time, so the cheaper one wins.
- **A success point can be worth more than the whole token bill.** If Sonnet 5.5 answered one more FAQ in a hundred, that extra $0.02 of value would be more than its extra token cost ($0.003). So run the evals before you route to the cheaper model.

For the business case around value (hours saved, payback, NPV), see [Stage 5 of Beyond Prompt Engineering](../../beyond-prompt-engineering/05-ai-business-problem-solving/README.md).

## Pillar 2: demand

Forecast tokens from how people use the product, not from a guess of requests per second:

```
tasks a day = users × sessions per user × tasks per session × (1 + retry rate)
tokens a day = Σ over use cases (tasks a day × tokens per task)
peak tokens per second = tokens a day ÷ 86,400 × peak-to-average ratio
```

With 5,000 users, 2 sessions a day, 3 tasks a session and 5% retries:

| | Value |
|---|---|
| Tasks a day | 31,605 |
| Tokens a day | 807 million (787 million input, 20 million output) |
| Peak hour (3× average) | 1.6 million input and 42,000 output tokens per minute |
| Month 6, at 15% user growth a month | 2× the tokens of month 1 |

Workload characteristics change the forecast:

- **Mix.** The agent is 25% of tasks but 91% of tokens. Forecast each use case on its own.
- **Shape.** Agents re-read their history (lesson 7), so input is 39× output here. Input and output have different prices and different limits.
- **Velocity.** Size for the peak, not the average. Scheduled work (the nightly report) can run in the quiet hours or on the Batch API, so leave it out of the peak.

Operating conditions change it too:

- **Retries.** Errors, timeouts and bad answers send tasks again. They add tokens without adding value.
- **Growth.** Re-run the forecast every month as users grow.
- **Rate limits.** Compare the peak input and output tokens per minute with the limits of your API tier before launch.

## Pillar 3: supply

Supply has two parts: **cost** (what one million tokens costs to make) and **availability** (enough capacity at the peak, with a spare for failures). Lessons 1 to 8 are the toolbox. This pillar puts them into one number for the whole product.

| Supply plan for the same demand | USD a month | USD per million tokens, blended |
|---|---|---|
| Sonnet 5.5 for everything, no caching | $53,281 | $2.20 |
| Sonnet 5.5 for everything, caching on | $13,980 | $0.58 |
| Cheapest passing model per use case, caching on | $11,955 | $0.49 |
| The same, plus the Batch API for the nightly report | $11,868 | $0.49 |

Claude API prices checked December 14, 2026. Caching does most of the work here: the agent is 91% of the tokens, and most of its input is history it already read.

**Self-hosting the easy use cases.** The lab also prices FAQ and triage on Llama 3.1 8B on H100 replicas, at an example $3.00 per GPU hour. One replica serves about 2,600 output tokens per second inside the SLO. The peak needs 149. With one spare replica for failover you pay for two replicas, at 1% utilization: $4,320 a month against $116 on Haiku 5.5. Self-hosting starts to win only with much more volume, flatter traffic and cheaper GPU hours (try `--users 500000 --peak 1.5 --gpu-hour 1.50` in the lab), and the table still leaves out the people who run the cluster.

```
blended USD per million tokens = supply cost a month ÷ tokens a month × 1,000,000
self-hosted utilization = average tokens per second ÷ (replicas × replica tokens per second)
```

## Pillar 4: monetization

Revenue has to cover the tokens and leave a margin:

```
gross margin = (revenue − token cost) ÷ revenue
price for a target margin = cost per task ÷ (1 − target margin)
break-even tasks per seat = seat price ÷ cost per task, rounded down
```

At $10 a seat a month, 5,000 seats bring $50,000 a month:

| Supply plan | Token cost a month | Gross margin after tokens |
|---|---|---|
| Sonnet 5.5, no caching | $53,281 | −7% |
| Sonnet 5.5, caching on | $13,980 | 72% |
| Routed, caching and Batch | $11,868 | 76% |

The same product loses money or makes a 76% margin, only from the supply plan. That is why inference engineering is a business skill.

**A flat seat price hides the heavy users.** Usage is never even:

| Segment | Share of users | Usage | Token cost a month | Margin at $10 a seat |
|---|---|---|---|---|
| Light | 50% | 0.3× average | $0.70 | 93% |
| Typical | 35% | 1.0× | $2.28 | 77% |
| Heavy | 12% | 2.4× | $5.68 | 43% |
| Power | 3% | 7.7× | $18.14 | −81% |

An average task costs $0.0125 on the routed plan, so one seat breaks even at 798 tasks a month. Common ways to keep the margin:

| Price model | Good for | Watch out for |
|---|---|---|
| Seat with a fair-use limit | Simple to buy and to forecast | Set the limit from the break-even tasks per seat |
| Seat plus a price per agent task | Heavy users pay for heavy use | Price per task at least cost ÷ (1 − target margin): $0.17 for the agent at 70% |
| Price per outcome (a resolved ticket) | Price follows value | You carry the cost of failed tasks: price from cost ÷ success rate |
| Internal chargeback | Platform teams that serve other teams | The same numbers, with a budget in place of revenue |

A usage price sits **between cost and value**: at least the cost-plus price, at most the value of the task to the user. For the agent, that is between $0.17 and $7.20.

## Design rules for token economics

1. **Measure value per task, by use case.** Without it you cannot tell a cheap token from a good one.
2. **Pick models by value after token cost.** A cheaper model that fails more often can cost you more than it saves.
3. **Forecast demand from users, sessions and tasks, per use case.** Size for the peak, keep scheduled work out of it, and add retries.
4. **Compute one blended cost per million tokens for the product.** Track it every month next to the gross margin.
5. **Include availability in self-hosted cost.** A spare replica and peak headroom set the real utilization.
6. **Price from the break-even, not from the average user.** Put a limit or a usage price on the heavy users.
7. **Pull the supply levers before you raise the price.** Caching, routing, Batch and shorter output (lessons 6 to 8) often move the margin more than a price change.

## In the lab

[Lab 9](../labs/README.md#lab-9-token-economics) runs the four pillars on the service desk example: value per task and per million tokens, the demand forecast, four supply plans and a self-hosted option, and the margin by plan and by user segment. Change the users, sessions, seat price or GPU price with flags. The exercise asks you to write `value_per_task()`, `value_per_mtok()`, `daily_tokens()`, `peak_tokens_per_s()`, `gross_margin()`, `max_cost_per_task()` and `break_even_tasks()`.

## Check yourself

1. A use case is worth $3 per successful task and succeeds 50% of the time. It uses 30,000 tokens per task. What is its value per million tokens?
2. 2,000 users, 4 sessions a day, 2 tasks a session, 5,000 tokens per task, peak 3× average. How many tokens a day, and how many tokens per second at the peak?
3. Your token cost is $12,000 a month and revenue is $40,000. What is the gross margin? You want 80%: what is the most the tokens may cost?
4. A seat costs $15 a month and an average task costs $0.02 in tokens. How many tasks a month can one seat use before it loses money?
5. Why is a cheaper model not always the cheaper choice?

<details><summary>Answers</summary>

1. Value per task = 0.5 × $3 = $1.50. Per million tokens: 1.50 ÷ 30,000 × 1,000,000 = $50.
2. 2,000 × 4 × 2 × 5,000 = 80 million tokens a day. 80,000,000 ÷ 86,400 × 3 ≈ 2,778 tokens per second at the peak.
3. (40,000 − 12,000) ÷ 40,000 = 70%. For 80%: 40,000 × (1 − 0.8) = $8,000 a month at most.
4. 15 ÷ 0.02 = 750 tasks.
5. Value comes from successful tasks. If the cheaper model fails more often, the value lost can be far more than the tokens saved. Compare value minus token cost, using success rates from your evals.

</details>
