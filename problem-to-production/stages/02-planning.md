# Stage 2: Planning

> Goal: decide whether the agent is worth building, what it will cost to run, which models it will use,
> who will build it, and how you will know at each step that it is on track.

| Time | Roles in the room | You need | You leave with |
|---|---|---|---|
| 3 hours | Product owner, engineering lead, finance partner, risk, an architect | Stage 1 deliverables, current model prices, a rough team cost | [Business case](../templates/capacity-and-cost.md), model strategy (first [ADR](../templates/adr.md)), [eval plan](../templates/eval-plan.md), plan and updated [risk register](../templates/risk-register.md) |

## The story so far

Stage 1 gave Brightly Bank a problem everyone agrees on, testable requirements and a "never" list. Now the
finance partner asks two questions: **what will it cost a month at full volume, and what is it worth?** And
the CISO asks a third: **may card numbers leave our network?**

## Why this stage exists

Model cost is a variable cost, paid per token, for ever. A design choice that adds 1,000 tokens to every
call adds cost to every one of the 45 million turns a month you are about to serve. Teams that skip this
stage find out from the invoice.

**Failure drill (illustrative, a composite of common incidents):** an agent's tool call returns an error the
model doesn't understand. The model retries. Each retry resends the whole conversation, so each costs more
than the last. There is no cap on calls per turn and no budget per session. Over a weekend one stuck
session runs thousands of calls. The fix is three lines in the design: a maximum number of model calls per
turn, a token budget per session, and an alert on cost per hour. The bank agent demo has all three
(`MAX_LLM_CALLS_PER_TURN`, `SESSION_BUDGET_CENTS` and the cost tracker in step 13). Put them in your plan now.

## Steps

1. **Draw one turn as model calls.** For Brightly Bank: a small router call (which sub-agent?) and an
   answer call with the tools and the policy. Estimate input and output tokens for each. The system prompt
   and tool list are the same on every call: that part can be cached.
2. **Price it (lab 2).** Cost per call, per conversation, per month at full volume, for at least three model
   mixes. Use list prices you checked this week; write the date next to them. Include cache writes and
   reads, and the Batch API discount for work that can wait (overnight summaries, evals).
3. **Price the value.** What is a contact the agent resolves worth? Get the number from finance, not from a
   vendor deck. Subtract the cost of the contacts the agent hands to people, because those now cost both.
4. **Decide the model strategy.** For each kind of call: which model, and where it runs.
   - An **enterprise API** (Claude through the Anthropic API, Amazon Bedrock, Google Cloud Vertex AI or
     Microsoft Foundry) gives the strongest models, no GPUs to run, and per-token pricing.
   - A **self-hosted open-weight model** (served with vLLM or SGLang) keeps data in your network and has a
     fixed cost that only pays off above a break-even volume (lab 2 computes it). It also brings work: GPUs,
     upgrades, security patches, evals.
   - Most enterprises end up **hybrid**, as the demo does: card numbers go to the self-hosted model,
     everything else to the enterprise API. Write the decision as an ADR with the numbers in it.
5. **Write the eval plan now, before any code.** A golden set of real (anonymised) conversations with the
   right outcome for each, safety and injection suites, and the thresholds a release must meet. Evals are
   your tests; you can't do test-driven development without them.
6. **Plan the team and the work.** Who owns the agent, the tools, the model tier, the evals, on-call.
   Milestones follow the stages of this playbook, each with its exit gate. Build a walking skeleton first:
   one contact type, end to end, through every layer, in the sandbox.
7. **Update the risk register.** Cost overrun, provider outage, rate limits, model deprecation, a key person
   leaving, a regulator's question you can't answer.

## Deliverables

| Deliverable | Template | Brightly Bank example |
|---|---|---|
| Business case with token costs | [capacity-and-cost.md](../templates/capacity-and-cost.md) | [worked example](../worked-example/02-business-case.md) |
| Model strategy ADR | [adr.md](../templates/adr.md) | [ADR-001](../worked-example/02-business-case.md#adr-001-hybrid-model-routing) |
| Eval plan | [eval-plan.md](../templates/eval-plan.md) | [worked example](../worked-example/02-business-case.md#eval-plan) |
| Plan and risk register | [risk-register.md](../templates/risk-register.md) | [worked example](../worked-example/01-problem-and-requirements.md#risk-register) |

## Hands-on: lab 2, tokenomics

```bash
cd labs
python3 run_stage.py 2
python3 check.py lab02            # write call_cost(), monthly_cost(), self_hosted_cost_per_mtok(), ...
```

What you will see: the same traffic costs about $747,000 a month on Opus 5.5 for everything, $373,500 on
Sonnet 5.5, and $314,100 with Haiku 5.5 routing and Sonnet 5.5 answering, all with prompt caching. Turn
caching off and the mixed setup costs $920,700. **Caching is the biggest single lever, and it is free.**

**Try this:** the CISO wants every turn on the self-hosted model. Use `self_hosted_cost_per_mtok()` and
`break_even_mtok_per_month()` with your own GPU quote. At what volume does it pay? What did you leave out of
the fixed cost (people, on-call, upgrades)?

## Exit gate

- [ ] Cost per conversation and per month, for at least three model mixes, with dated prices
- [ ] Net value per month, with finance's number for the value of a resolved contact
- [ ] A model strategy ADR, signed by the architect and the CISO
- [ ] An eval plan with a golden set owner and release thresholds
- [ ] Budget guards in the design: calls per turn, tokens per session, cost alerts
- [ ] A plan with milestones that match the stage gates, and a named owner for each

## Common mistakes

| Mistake | What to do instead |
|---|---|
| Pricing one call, not one task | A task is several turns; a turn is several calls; multiply it out |
| Ignoring caching or counting it as a later optimisation | Design the prompt so the stable part comes first; it changes the cost model by a factor of 2 or more |
| Comparing self-hosting on GPU price alone | Add people, on-call, idle hours, upgrades, evals and security patching |
| Quoting prices from memory | Check the provider's pricing page and write the date next to the number |
| Leaving evals until after the build | Write the golden set now; it is how you will know the build works |

## Go deeper

- [Tokenomics and inference engineering deep dive](../deep-dives/tokenomics-and-inference.md)
- [Inference Engineering lesson 9: token economics](../../inference-engineering/lessons/09-token-economics.md)
  and [lesson 6: serving choices and cost](../../inference-engineering/lessons/06-serving-choices-and-cost.md)
- [Model supply: open weight to enterprise](../deep-dives/model-supply.md)
- [Responsible AI and evaluation](../../beyond-prompt-engineering/04-responsible-ai-evaluation/)

## Check yourself

1. Why does prompt caching change the business case more than switching from one mid-size model to another?
2. Name three costs of self-hosting that don't appear on the GPU invoice.
3. Which two numbers do you need from outside engineering before the business case is credible?
