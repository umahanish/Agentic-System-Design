# Bank 8: Forward deployed: customer scenarios

A forward deployed engineer (FDE) works inside a customer's organisation to make AI work in their
real environment: messy data, strict security, busy people and a deadline. FDE interviews test
engineering depth **and** how you handle people. Many companies run a customer role-play round, so
practise these out loud with a partner playing the client.

### FD-01: "We want agents everywhere"
**Role:** FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** You arrive at a logistics company. The COO says: "We want AI agents everywhere. Our
> competitors have them. Start wherever you think is best." You have one week to come back with a plan.
> How do you spend the week?

**What the interviewer is testing:** structured discovery: turning a vague ambition into one valuable,
feasible first use case.

**Model answer**

1. **Find the pain, not the technology.** Interview people who do the work: dispatch, customer
   service, finance, warehouse supervisors. Ask what takes time, what goes wrong, and what they would
   stop doing if they could. Watch the work for an hour; people describe their jobs differently from how
   they do them.
2. **Collect numbers.** Volumes, time per task, error rates and cost. Without a baseline you cannot
   show value later.
3. **List candidate use cases** and score them on value (time or money saved), feasibility (data
   available, systems reachable through APIs), risk (what happens when it is wrong), and how soon it can
   show results.
4. **Check constraints early:** security and data rules, which model providers are approved, who owns
   the systems, and procurement timelines.
5. **Come back with one recommendation** and two alternatives: the problem, the users, the success
   metric, a 6-week plan, and what you need from them (a business owner, data access, two experts'
   time).

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Interviews and observes the people doing the work | Starts building a general agent platform |
| Collects baseline numbers | Has no way to measure value |
| Scores use cases on value, feasibility and risk | Picks the most exciting demo |
| Recommends one use case with a clear ask | Returns with a list of 20 ideas |

**Follow-ups**

- The COO already has a favourite idea that scores badly. What do you say?
- Which questions do you ask in the first meeting?
- How do you get time from experts who are too busy?

**Go deeper:** [Problem statement template](../../problem-to-production/templates/problem-statement.md) ·
[AI business problem solving](../../beyond-prompt-engineering/05-ai-business-problem-solving/README.md)

### FD-02: Scoping a six-week pilot
**Role:** FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** The client picked "an assistant for customer service agents that drafts replies to
> shipment-delay emails". You have six weeks and two client engineers. Write the scope, the success
> criteria and the plan.

**What the interviewer is testing:** scoping that protects the outcome: clear in and out, agreed
metrics, and early risk.

**Model answer**

1. **In scope:** delay emails in English for one region; drafts that a human agent reviews and sends;
   read-only access to shipment tracking. **Out of scope:** sending without review, other email types,
   other languages, write access to systems. Write it down and get it signed.
2. **Success criteria, agreed now:** share of drafts sent with no or minor edits (for example 60%),
   handling time per email (for example 30% lower), no draft with a wrong shipment status in the
   evaluation set, and agent satisfaction.
3. **Plan.**
   - Week 1: access, data, baseline measurement, eval set of 200 past emails with good replies.
   - Weeks 2 and 3: build the drafting flow, tracking tool, first evals; daily feedback from two pilot
     agents.
   - Week 4: security review, guardrails, logging; pilot with 5 agents.
   - Week 5: pilot with 20 agents, measure against baseline.
   - Week 6: results, decision and production plan.
4. **Risks up front:** tracking API access (often the slowest), email data privacy approval, and agent
   adoption. Start the access requests on day one.
5. **Cadence:** a weekly demo and a one-page status for the sponsor.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Writes explicit in-scope and out-of-scope lists | "We'll see how far we get" |
| Agrees measurable success criteria before building | Defines success after the demo |
| Keeps a human sending the reply in the pilot | Automates sending in week two |
| Starts slow approvals on day one | Discovers access problems in week four |

**Follow-ups**

- In week three, the sponsor asks to add Arabic emails. What do you do?
- The pilot hits 45% instead of 60%. Is it a failure?
- What goes into the production plan?

**Go deeper:** [Stage 2: planning](../../problem-to-production/stages/02-planning.md) ·
[Requirements template](../../problem-to-production/templates/requirements.md)

### FD-03: "No data leaves our building"
**Role:** FDE · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** Two weeks into a deployment at a bank, the information security team blocks the use of
> any hosted model API. The business sponsor is angry and asks you to "find a way around security".
> What do you do?

**What the interviewer is testing:** working with security instead of around it, and finding options.

**Model answer**

1. **Refuse to work around security,** clearly and calmly, and say why: it would risk the client and the
   relationship, and it would not survive an audit.
2. **Understand the real concern.** Meet the security team. Is it data residency, retention, training on
   their data, a specific regulation, or lack of a contract? Each has a different answer.
3. **Offer options:**
   - the model through their existing cloud provider in an approved region, under their existing
     agreement, with no data retention;
   - a self-hosted open-weight model inside their environment for sensitive steps;
   - redaction or tokenisation so identifiers never leave;
   - a narrower first use case that uses only non-sensitive data.
4. **Do the paperwork that unblocks:** a data flow diagram, a threat model, the provider's security
   documentation, and a data protection impact assessment draft. Security teams say yes to clear
   designs.
5. **Reset the plan** with the sponsor: what changes in scope and timeline for each option.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Says no to bypassing security and explains why | Quietly uses a personal API key |
| Finds the specific concern behind the block | Argues that "everyone uses APIs" |
| Offers several compliant options | Gives up on the project |
| Produces the documents that get approval | Waits for security to change its mind |

**Follow-ups**

- The self-hosted model is noticeably weaker. How do you present that trade-off?
- How long does a typical approval take, and how do you plan around it?
- What would you put in the data flow diagram?

**Go deeper:** [Zero trust for agents](../../problem-to-production/deep-dives/zero-trust.md) ·
[Self-hosted options](../../00-reference-architecture/05-production-readiness.md#5-self-hosted-options)

### FD-04: The data is a mess
**Role:** FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** The client's knowledge base for their field engineers has 30,000 documents: duplicates,
> outdated versions, scanned PDFs and Word files with tracked changes. The pilot assistant gives
> conflicting answers. The client expected you to "just connect it". What now?

**What the interviewer is testing:** practical data work, and making the client part of the solution.

**Model answer**

1. **Measure the mess.** Count duplicates (near-duplicate detection), documents with no owner, documents
   not updated in years, and scanned versus text files. Show the client numbers, not complaints.
2. **Start narrow.** Pick the 500 to 2,000 documents behind the most frequent questions (from search
   logs or the experts) and clean those first.
3. **Fix at the source where possible.** Agree with document owners which version is current; archive
   the rest. Index only documents marked current, with owner and review date in the metadata.
4. **Automate what you can:** deduplication, OCR for scans, accepting tracked changes, and detecting
   conflicting statements for review.
5. **Make conflicts visible.** When two current documents disagree, the assistant shows both and flags
   it; the report of conflicts goes to the content owners every week.
6. **Agree ownership** of content quality with the client: you build the pipeline, they own the
   content.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Quantifies the problem for the client | Complains that the data is bad |
| Starts with the documents behind frequent questions | Tries to clean all 30,000 |
| Fixes versions and ownership at the source | Lets the model pick between versions |
| Makes conflicts visible and gives content ownership to the client | Hides conflicts behind confident answers |

**Follow-ups**

- How do you find the documents behind the most frequent questions with no search logs?
- What metadata would you require for a document to be indexed?
- How do you keep it clean after you leave?

**Go deeper:** [RG-01: the answer is in the index](02-rag-and-knowledge.md#rg-01-the-answer-is-in-the-index-but-the-bot-gets-it-wrong)

### FD-05: The team that fears the agent
**Role:** Architect, FDE · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** The claims processing team at an insurer is resisting your pilot. They give little time,
> report every small error loudly, and their manager says the agent "will never understand our work".
> Some of them believe it will replace them. How do you handle this?

**What the interviewer is testing:** change management and empathy, without losing honesty or the
delivery.

**Model answer**

1. **Listen first.** Meet the team without the sponsor. Ask what worries them and what in their work is
   tedious. Their fear may be reasonable; do not dismiss it.
2. **Be honest about the purpose** as far as the client allows. Do not promise "no one will lose their
   job" if you cannot know it. Do explain what the pilot changes and that their expertise defines what
   good looks like.
3. **Give them ownership.** Make two respected team members the experts who write the eval cases and
   review failures. Their criticism becomes the test suite.
4. **Start with what they dislike.** Aim the first version at the tedious part (gathering documents,
   first drafts), not at their judgement.
5. **Treat their error reports as gifts.** Track them visibly, fix them quickly, and show the fix.
6. **Escalate carefully.** If resistance blocks the pilot, discuss it with the sponsor in terms of
   adoption risk and what support the team needs, not as blame.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Listens to the team and takes their concerns seriously | Tells them to trust the technology |
| Is honest and does not make promises it cannot keep | Promises nobody will be affected |
| Turns their expertise and criticism into evals | Works around them |
| Targets tedious work first | Targets their core judgement first |

**Follow-ups**

- The manager asks you privately whether the team will be reduced. What do you say?
- How do you measure adoption, not just accuracy?
- What would you do if the team is right that the agent cannot do the job?

**Go deeper:** [Trainer guide on stakeholder exercises](../../beyond-prompt-engineering/trainer-guide.md)

### FD-06: From demo to production in two weeks
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** An executive saw your demo on Friday and announced to the company that it will be live
> for 10,000 employees in two weeks. The demo has no sign-in, no logging, no evals and runs on your
> laptop. What do you do on Monday?

**What the interviewer is testing:** managing expectations with facts, and finding a safe path to
show progress.

**Model answer**

1. **Meet the executive early on Monday** with a one-page view: what the demo proves, what production
   needs (sign-in, permissions, logging, evals, guardrails, support, security review), and the risk of
   skipping them (data leaks, wrong answers at scale, a public failure with their name on it).
2. **Offer a path that keeps the momentum:**
   - in two weeks: a limited release to 100 to 200 volunteers with sign-in, logging, a feedback button,
     basic guardrails and a clear "pilot" label;
   - in six to eight weeks: company-wide release after evals, a security review and a load test.
3. **Make it easy to say yes:** a dated plan, the decisions you need from them, and the weekly metric
   they will see.
4. **Start the long tasks on Monday:** security review, identity integration and support process.
5. **Document the decision** whichever way it goes.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Explains the gap in business risk terms | Says "impossible" with no alternative |
| Offers a staged release that keeps momentum | Agrees to the two weeks and cuts corners |
| Starts the slow approvals immediately | Waits for a decision before starting anything |
| Documents the decision and risks | Relies on a hallway conversation |

**Follow-ups**

- The executive insists on two weeks for everyone. What is the minimum you would accept?
- What does "production-ready" mean on one page?
- How do you avoid this situation next time?

**Go deeper:** [Prototype to production](../../00-reference-architecture/01-prototype-to-production.md) ·
[Readiness checklist](../../problem-to-production/templates/readiness-checklist.md)

### FD-07: The feature you should not build
**Role:** FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A client asks you to make their HR assistant read employees' emails and Slack messages
> to "detect disengagement early" and alert managers. They are a large customer and the request is
> urgent. How do you respond?

**What the interviewer is testing:** judgement, ethics, and saying no well while keeping the customer.

**Model answer**

1. **Recognise the risks:** employee monitoring of this kind raises serious privacy, legal and trust
   problems, and in many places employment law and data protection rules restrict it. In the EU, AI
   that monitors and evaluates workers' behaviour is in the AI Act's high-risk list, and emotion
   recognition in the workplace is prohibited. It may also break your own company's usage policies.
2. **Understand the goal behind it.** They want to reduce unexpected resignations. That is a legitimate
   goal.
3. **Say no to the method clearly,** without lecturing, and bring your own company's account team and
   legal in early. Do not quietly build a smaller version.
4. **Offer better options:** anonymous, aggregated engagement surveys with an assistant that summarises
   themes; better exit interview analysis; helping managers with check-in conversations; opt-in tools
   employees choose to use.
5. **Feed it back** to your product team: what customers are asking for and why you declined.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Recognises the legal and ethical problem | Builds it because the customer is large |
| Finds the legitimate goal behind the request | Refuses and walks away |
| Involves their own legal and account teams early | Decides alone |
| Offers alternatives that respect employees | Builds a "light" version quietly |

**Follow-ups**

- The client says their lawyers approved it. Does that change your answer?
- Where is the line between analytics and surveillance?
- How do you tell the client's sponsor without damaging the relationship?

**Go deeper:** [SG-07: the EU AI Act question](04-security-and-guardrails.md#sg-07-the-eu-ai-act-question)

### FD-08: It works on your laptop, not in their network
**Role:** FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** On deployment day at the client, the agent fails: model calls time out, the SSO login
> loops, and one MCP server cannot reach the ticketing system. The client's network team is available for
> one hour. How do you use that hour?

**What the interviewer is testing:** calm, systematic debugging in an unfamiliar enterprise
environment.

**Model answer**

1. **Split the problems; they may share a cause.** Corporate networks often have an outbound proxy
   with TLS inspection, strict firewall rules and DNS differences.
2. **Model calls timing out:** check the proxy settings in the container (`HTTPS_PROXY`), whether the
   client's TLS inspection certificate is trusted inside your image, and whether the model endpoint is on
   the allow-list.
3. **SSO loop:** compare the redirect URI registered with their identity provider with the actual URL
   (host, path, http versus https behind the load balancer), cookie settings for their domain, and clock
   skew.
4. **MCP server cannot reach ticketing:** a firewall rule from your subnet, DNS resolution of internal
   names, or a missing service account.
5. **Use the hour well:** bring a prepared checklist with the exact hosts, ports and URLs you need; test
   each with `curl` from inside the container while they watch; record every change.
6. **Afterwards:** add a pre-deployment connectivity checklist to your playbook, and request network
   rules a week before deployment day next time.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Suspects shared causes like proxies and TLS inspection | Debugs three problems separately at random |
| Tests from inside the container with exact hosts | Tests from their laptop |
| Arrives with a prepared list of required endpoints | Asks the network team to "open everything" |
| Turns the lessons into a pre-deployment checklist | Fixes it and forgets |

**Follow-ups**

- How would you check whether TLS inspection is breaking the connection?
- Which logs would you ask the network team for?
- How do you ship a container that works behind any proxy?

**Go deeper:** [Docker flow](../../problem-to-production/visual-journey/docker-flow.md) ·
[Stage 4: sandbox](../../problem-to-production/stages/04-sandbox.md)

### FD-09: Leaving it in good hands
**Role:** FDE · **Level:** Senior (6 to 8 years) · **Time:** 10 minutes

> **Scenario:** Your engagement ends in four weeks. The agent you built is in production and working.
> The client's team has two developers who have never run an LLM system. How do you make sure it still
> works six months after you leave?

**What the interviewer is testing:** sustainable hand-over: skills, documentation, operations and
ownership.

**Model answer**

1. **Name owners** on the client side: a product owner, a technical owner, and an on-call rota.
2. **Pair, then reverse.** For two weeks they watch and help; for two weeks they lead and you watch.
   They should do a release, an eval update and an incident drill themselves before you leave.
3. **Leave operational assets:** runbooks for the top incidents, dashboards with SLOs, alert rules, the
   eval suite in CI, and an architecture decision record for each major choice.
4. **Plan for change:** a calendar for model version reviews, the process for prompt changes, how to add
   eval cases from feedback, and a cost review each month.
5. **Agree the support path** after you leave (who they call, what is included) and a check-in at 30 and
   90 days.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Names client owners and an on-call rota | Leaves a wiki page |
| Pairs, then lets them lead while still there | One handover meeting on the last day |
| Leaves runbooks, dashboards, evals and ADRs | Leaves only the code |
| Plans for model changes and follow-up check-ins | Assumes nothing will change |

**Follow-ups**

- What are the three runbooks you would write first?
- How do you check that their team can actually do a release?
- What would make you recommend extending the engagement?

**Go deeper:** [ADR template](../../problem-to-production/templates/adr.md) ·
[Runbook template](../../problem-to-production/templates/runbook.md)

### FD-10: The CFO wants the business case
**Role:** Architect, FDE · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** After a successful pilot of an invoice-processing agent, the CFO asks for a business case
> before funding the rollout: "Show me the return, the risks and the payback period." Build it.

**What the interviewer is testing:** turning pilot data into a credible financial case.

**Model answer**

1. **Start from measured pilot data:** invoices processed, time per invoice before and after, error and
   rework rate, share needing human review, and cost per invoice for the model and infrastructure.
2. **Value.** Hours saved x loaded hourly cost, plus value from faster processing (early payment
   discounts, fewer late fees) and fewer errors. Be conservative: count only what the pilot measured;
   list other benefits separately.
3. **Cost.** Build and rollout effort, model and infrastructure costs at full volume (with growth),
   operations and support, change management and training, and ongoing evals and governance.
4. **Payback and sensitivity.** Payback period, and how it changes if adoption is 50% lower or model
   costs 2 times higher. Show the break-even volume.
5. **Risks and mitigations:** accuracy on new suppliers, dependence on one provider, regulatory or audit
   requirements, and staff adoption, each with a mitigation and an owner.
6. **Ask** for a staged rollout with a checkpoint: funding for phase 1 and the metrics that unlock
   phase 2.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Uses measured pilot numbers | Uses vendor benchmark claims |
| Counts all costs, including operations and change | Counts only model API cost |
| Shows payback with a sensitivity analysis | One optimistic number |
| Proposes a staged rollout with checkpoints | Asks for full funding at once |

**Follow-ups**

- The pilot ran on the cleanest invoices. How do you adjust the numbers?
- How do you value "staff can do higher-value work"?
- What would make you recommend not rolling out?

**Go deeper:** [Capacity and cost template](../../problem-to-production/templates/capacity-and-cost.md) ·
[Token economics](../../inference-engineering/lessons/09-token-economics.md)
