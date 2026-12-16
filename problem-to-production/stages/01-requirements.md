# Stage 1: Problem and requirements

> Goal: agree what problem the agent solves, for whom, how you will know it worked, and what it must never
> do, written so that a tester can say pass or fail to every line.

| Time | Roles in the room | You need | You leave with |
|---|---|---|---|
| 3 hours | Product owner, a domain expert (here: a contact-centre lead), an engineer, someone from risk or compliance | Access to real (anonymised) customer contacts, the current process, its numbers | [Problem statement](../templates/problem-statement.md), [requirements](../templates/requirements.md), first entries in the [risk register](../templates/risk-register.md) |

## The story so far

Brightly Bank has 5 million retail customers. Its contact centre answers about 1.2 million chats and calls a
month. A third are about balances, recent transactions, cheque books and lost cards. The head of
customer service wants "an AI agent". The demo in
[agent-demos/banking-agent-demo](../../agent-demos/banking-agent-demo/) shows what one could look like. Your
job in this stage is to turn "an AI agent" into something the bank can build, test and be held to.

## Why this stage exists

In February 2024 a Canadian tribunal ruled against Air Canada in *Moffatt v. Air Canada* (2024 BCCRT 149).
The airline's website chatbot told a customer he could apply for a bereavement fare after travelling. The
policy page said the opposite. Air Canada argued the chatbot was a separate entity responsible for its own
actions. The tribunal rejected that: the chatbot is part of the airline's website, so the airline is
responsible for what it says. Air Canada was ordered to pay about CA$812 in damages and fees.

The amount was small. The lesson is not: **what your agent says, your company has said.** A requirement
like "the agent shall answer policy questions only from the current policy source, and shall cite it" would
have been written in this stage, tested in stage 5 and checked by an eval on every release.

## Steps

1. **Write the problem, not the solution.** One paragraph: who has the problem, what it costs them now, and
   what changes if it is solved. No mention of AI. *Done when* the domain expert says "yes, that is the
   problem" and nobody in the room can read a technology into it.
2. **Measure today.** Volumes per contact type, handling time, cost per contact, satisfaction, error rate,
   and the busiest hour. These are the baseline every later claim is compared with. *Done when* each
   number has a source and a date.
3. **Ask whether it needs an agent at all.** A lost card is a fixed procedure: a form or a workflow may beat
   an agent on cost, speed and risk. Use the ladder from [From LLM to graph](../../llm-to-graph/README.md):
   choose the lowest rung that meets the bar. *Done when* each contact type in scope says which rung it gets
   and why.
4. **Set success metrics.** Business (share of contacts resolved without a person, cost per resolved
   contact, satisfaction), quality (task success on the eval set, policy accuracy), and guardrail metrics
   that must not get worse (complaints, fraud losses, wrong payments). *Done when* each metric has a target
   and a way to measure it.
5. **Draw the boundary.** In scope, out of scope, and **never**: the things the agent must never do whatever
   anyone types. For a bank: never move money without a fresh one-time code, never show a full card number,
   never give financial advice, never promise a refund the policy doesn't allow. *Done when* risk signs the
   "never" list.
6. **Write functional requirements in EARS form.** EARS (Easy Approach to Requirements Syntax) gives every
   requirement one of five shapes: ubiquitous ("The agent shall ..."), event-driven ("When ..."),
   state-driven ("While ..."), optional ("Where ..."), unwanted behaviour ("If ... then ..."). Unwanted
   behaviour is where agent requirements earn their keep: "If the model provider does not answer within 10
   s, then the agent shall offer balances from the core banking system and a human."
7. **Write non-functional requirements with a number and a unit.** Latency as a percentile (first token p95 under 1.5 s, full answer p95 under 6 s),
   availability per month (99.9%), cost per conversation ($0.02), peak load, data residency, retention, accessibility,
   languages. *Done when* the linter in lab 1 passes every line.
8. **List the regulations and policies that apply.** For Brightly Bank: card data (PCI DSS), personal data
   (GDPR or your local law), the banking regulator's rules on outsourcing and on AI, complaints handling,
   record keeping. You don't need to be a lawyer; you need to know who to ask and what they need from you.
9. **Start the risk register.** Every "never" item, every regulation, every assumption you could not check.

## Deliverables

| Deliverable | Template | Brightly Bank example |
|---|---|---|
| Problem statement | [problem-statement.md](../templates/problem-statement.md) | [worked example](../worked-example/01-problem-and-requirements.md#problem-statement) |
| Requirements (functional and non-functional) | [requirements.md](../templates/requirements.md) | [worked example](../worked-example/01-problem-and-requirements.md#requirements) |
| Risk register (first entries) | [risk-register.md](../templates/risk-register.md) | [worked example](../worked-example/01-problem-and-requirements.md#risk-register) |

## Hands-on: lab 1, the requirements linter

```bash
cd labs
python3 run_stage.py 1            # lint Brightly Bank's first draft
python3 check.py lab01            # now write exercises/lab01.py
python3 run_stage.py 1 --mine     # and run the stage with your code
```

You write four functions: `vague_words()`, `is_measurable()`, `ears_pattern()` and `lint()`. The first
draft has "The agent shall be fast and secure" and "Scalable to millions of users, etc." Rewrite them until
they pass. **Try this:** put the linter in CI so a pull request that adds "fast" to requirements.md fails.

## Exit gate

- [ ] The problem statement names the people, the cost today and the change, and mentions no technology
- [ ] Every contact type in scope has a rung (form, workflow, single call, agent) and a reason
- [ ] Every non-functional requirement has a number and a unit; the linter passes
- [ ] The "never" list is signed by risk
- [ ] Each success metric has a baseline, a target and a way to measure it
- [ ] Open questions and assumptions are in the risk register with an owner

## Common mistakes

| Mistake | What to do instead |
|---|---|
| Starting from the model ("we'll use the newest model") | Start from the job and the numbers; the model is a stage 2 and 3 decision |
| "Millions of users" as a requirement | Customers, share active, sessions, turns, peak factor: stage 3 turns them into requests per second |
| Average latency | A percentile: averages hide the customers who wait |
| No unwanted-behaviour requirements | For each tool and each dependency, ask "if this fails or is abused, then what?" |
| Accuracy as the only quality metric | Add guardrail metrics that must not get worse: complaints, wrong payments, escalations that came too late |

## Go deeper

- [Beyond Prompt Engineering, stage 5: AI business problem solving](../../beyond-prompt-engineering/05-ai-business-problem-solving/)
- [From LLM to graph](../../llm-to-graph/README.md): when not to build an agent
- [Banking domain design](../../02-banking/README.md) for the full scenario

## Check yourself

1. Rewrite "The agent shall respond quickly" as a testable, EARS-shaped requirement.
2. Why is "If the payment service is unavailable, then the agent shall ..." more valuable than another
   happy-path requirement?
3. What did the Air Canada ruling change about who is responsible for an agent's answers?
