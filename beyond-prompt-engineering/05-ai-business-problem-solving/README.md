# Stage 5: AI Business Problem Solving

> **Roadmap card:** Focus: process improvement and ROI. Advanced: Microsoft AB-731.
> **Session length:** 3 hours. **Files:** this lesson, [demo session](demo-session.md), [lab](lab.md), [business case template](business-case-template.md), [cert prep](cert-prep.md), [visual guide](visual-guide.md), code in [`../code/stage5_roi.py`](../code/stage5_roi.py).

![Payback curve for the service desk copilot](../assets/roi-payback.svg)

## 1. The idea in one sentence

The hard part of AI at work is no longer building it. It is **choosing the right process, proving the value with numbers a finance partner trusts, and getting people to use it.**

Stages 1 to 4 built a service desk assistant that answers from policy, triages tickets, acts with approval and is measured. This stage asks the question every sponsor asks: *was it worth it, and what should we do next?*

## 2. Start from the process, not the tool

A bad first question: "Where can we use Copilot?" A good one: "Which process costs us the most time, error or delay, and why?"

Walk the process before you pick a tool:

1. **Map it.** Draw every step from trigger to done, with who does it and how long it takes. Ticket data, time studies and a morning of shadowing beat any estimate.
2. **Find the waste.** Waiting, rework, hand-offs, looking things up, retyping between systems.
3. **Ask what kind of work each step is.**

| Kind of step | Example in IT | Best fit |
|---|---|---|
| Fixed rules, structured data | Route a ticket by category | Plain automation, no AI ([stage 2](../02-workflow-automation/README.md) rules mode) |
| Reading or writing language | Summarize a ticket, draft a reply, answer a policy question | A model with good context ([stage 1](../01-context-engineering/README.md)) |
| Several steps that depend on what is found | Look up a ticket, check a policy, unlock an account | An agent with tools and approval ([stage 3](../03-agent-development/README.md)) |
| Judgement with real consequences | Approve an exception, handle a security incident | A person, helped by AI, never replaced by it |

Use AI where language or judgement is the bottleneck. Use plain automation everywhere else; it is cheaper and predictable.

## 3. Pick the right first use case

Score every candidate before you build. Five service desk ideas, scored 1 to 5:

| Candidate | Value | Feasibility | Risk (5 = low) | Data ready | Total | Verdict |
|---|---|---|---|---|---|---|
| Policy questions answered with citations | 4 | 5 | 4 | 5 | 18 | Start here |
| Ticket triage and routing | 4 | 5 | 4 | 4 | 17 | Do next, rules first |
| Draft replies for agents to edit | 3 | 4 | 5 | 4 | 16 | Quick win |
| Self-service account unlock | 5 | 3 | 2 | 3 | 13 | Later, needs identity controls and approval |
| Predict outages from logs | 5 | 2 | 3 | 2 | 12 | Research, not a pilot |

Good first projects are frequent, painful, low-risk, with data you already have and a result you can measure in weeks.

## 4. Measure the baseline first

No baseline, no ROI. Before the pilot, record:

| Measure | Where it comes from | Our example |
|---|---|---|
| Volume | Ticketing system | 6,000 tickets per month |
| Handling time | Ticket timestamps, time study | 18 minutes per ticket |
| Cost of an hour | Finance: salary plus overheads (the "loaded" cost) | $45 |
| Quality | Reopen rate, satisfaction score | Measure, even if you do not put it in the money |
| Risk | Incidents, audit findings | Measure, even if you do not put it in the money |

## 5. Where the value comes from

| Lever | In our model | Watch out for |
|---|---|---|
| **Deflection:** the problem is solved without an agent | 25% of tickets, once people use it | People need to trust the answers first (stage 4 evidence) |
| **Assist:** the agent is faster with help | 20% less time on the rest | Review time eats some of it |
| **Quality:** fewer errors and reopens | Not in the money, reported beside it | Easy to claim, hard to prove: measure it |
| **Risk:** fewer policy breaches | Not in the money | Same |

Say this out loud in every business case: **hours saved are capacity, not cash.** They become money only when the time goes to work you would otherwise pay for: backlog, fewer contractors, hires you avoid. The lab shows how much the numbers move when only half the time turns into cash.

## 6. What it costs

| Cost | Our example | Notes |
|---|---|---|
| Build | $60,000 once | People, integration, testing |
| Change and training | $15,000 once | Often forgotten, often decisive |
| Platform | $2,000 per month | Licences, hosting |
| Run and improve | $3,000 per month | Someone owns the golden set, the prompts and the knowledge base |
| AI usage | $0.054 per ticket | 3 calls of 2,500 input and 400 output tokens at $4 and $20 per million tokens |

AI usage is the smallest line. That surprises most sponsors, and it is why the lab shows that doubling the model price barely moves the answer while adoption moves it a lot.

## 7. The ROI model

The code in [`bpe/roi.py`](../code/bpe/roi.py) is short enough to read in a meeting:

```text
adoption(month)  = rises from 0 to 100% over the ramp (6 months)
hours saved      = deflected tickets x 18 min + assisted tickets x 18 min x 20% - review time
benefit          = hours saved x $45
net per month    = benefit - AI usage - platform - run
payback          = first month the running total covers the one-time cost
NPV              = net per month, discounted at 8% a year, over 36 months, minus one-time cost
```

```bash
cd ../code
python stage5_roi.py
```

| Scenario | Hours saved per month | Net benefit per month | Payback | 3-year NPV | 3-year ROI |
|---|---|---|---|---|---|
| Conservative | 408 | $13,036 | month 12 | $272,180 | 122% |
| Expected | 695 | $25,951 | month 6 | $680,813 | 296% |
| Optimistic | 946 | $37,246 | month 4 | $1,056,161 | 454% |

Always present three scenarios. A single number invites an argument; a range invites a decision.

## 8. Sensitivity: which assumption matters

The same tool moves each input 25% down and up and shows the effect on NPV. Handling time, hourly cost and volume move NPV by roughly $230,000 each way. The model price moves it by about $1,300. So spend your measurement effort on handling time and adoption, not on token prices.

## 9. Adoption is the project

The model assumes adoption ramps up over six months. That only happens if someone makes it happen:

- **Sponsor:** a leader who owns the result, not just the budget.
- **Champions:** a few respected people in each team who use it first and help others.
- **Training:** short, role-based, built on real tickets.
- **Feedback loop:** a way to report a bad answer, and someone who fixes it within days.
- **Measure use:** active users, deflection rate and handling time every month, against the baseline.

## 10. Governance: show your stage 4 evidence

Sponsors and risk teams ask the same questions every time. Answer them with evidence you already have:

| They ask | You show |
|---|---|
| Is it accurate? | Golden-set scorecard from [stage 4](../04-responsible-ai-evaluation/README.md) |
| Does it protect personal data? | PII columns and the redaction design |
| What can it do on its own? | The approval step from [stage 3](../03-agent-development/README.md) and the audit log |
| Who is accountable? | A named owner, an AI council or review board, and the release gate |
| What if it goes wrong? | The rollback plan and the human route that always stays open |

## 11. Tell the story on one page

A business case a sponsor reads in five minutes: the problem in numbers, the proposed change, the three scenarios, the risks and how you control them, what you need, and how you will know it worked. Use the [template](business-case-template.md). `python stage5_roi.py --markdown business-case-numbers.md` writes the numbers section for you.

## 12. Key terms

| Term | Meaning |
|---|---|
| Baseline | The measured performance before the change |
| Deflection | Work that no longer reaches a person because self-service solved it |
| Loaded hourly cost | Salary plus benefits and overheads, per hour |
| Payback period | Months until cumulative net benefit covers the one-time cost |
| NPV | Net present value: future net benefits in today's money, minus the cost |
| Sensitivity analysis | Changing one assumption at a time to see which ones matter |
| Build, buy or extend | Make your own, use a product as is, or customize a product |
| Champions program | Early adopters who help their teams use a new tool |

## 13. Check your understanding

1. Why is "where can we use Copilot?" a weaker starting question than "which process costs us the most?"
2. A sponsor says "695 hours saved a month means we can cut four people." What is wrong with that?
3. Which input would you measure most carefully before the pilot, and why?
4. Ticket routing works with simple rules. Should it use a model? What would change your answer?

Answers are in the [trainer guide](../trainer-guide.md#stage-5-quiz-answers).
