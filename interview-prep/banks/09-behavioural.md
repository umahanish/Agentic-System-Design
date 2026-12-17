# Bank 9: Behavioural scenarios

Behavioural rounds decide many offers at 4 to 8 years. Interviewers want **your** story, with
numbers, told in about two minutes. Use STAR: **Situation** (one or two sentences), **Task** (what
you owned), **Action** (most of the time, in "I" not "we"), **Result** (a number and what you
learned). Prepare 6 to 8 true stories that you can bend to fit these questions.

The model answers below are **example stories** to show the shape and depth. Students should replace
them with their own experience; an interviewer will ask follow-ups that a borrowed story cannot
survive.

### BH-01: The model you shipped was wrong
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 5 minutes

> **Scenario:** "Tell me about a time an AI or ML system you built made a mistake in production that
> affected users. What happened and what did you do?"

**What the interviewer is testing:** ownership, honesty, and learning that changes the system, not
only the person.

**Model answer**

1. **Situation:** "Our document assistant for a sales team started citing an old price list after a
   pricing change. About 40 quotes in two days used wrong prices."
2. **Task:** "I owned the retrieval pipeline, so I led the fix."
3. **Action:** "I turned off answers about prices within an hour and told the sales leads which quotes
   to check. I found that the indexer only added new documents and never removed replaced ones. I
   changed it to sync deletions, added effective dates to the metadata, and added 20 price questions
   to our eval set with the current answers. I wrote a blameless post-incident review."
4. **Result:** "No repeat in eight months. We also added a freshness alert when a source changes and
   the index does not."
5. **What I learned:** "Test what the system forgets, not only what it knows."

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Says what went wrong plainly and owns their part | Blames the data team or the model |
| Contains the harm first, then fixes the cause | Jumps straight to the code fix |
| Changes the system (evals, alerts) | "I was more careful after that" |
| Gives numbers for impact and result | Vague about scale |

**Follow-ups**

- How did you tell the users and their managers?
- What would you do differently in the first hour?
- How did you know the fix worked?

**Go deeper:** [Post-incident review template](../../problem-to-production/templates/postmortem.md)

### BH-02: You disagreed with a senior decision
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 5 minutes

> **Scenario:** "Tell me about a time you disagreed with a technical decision made by someone more
> senior. How did you handle it?"

**What the interviewer is testing:** influence with evidence, respect, and committing once decided.

**Model answer**

1. **Situation:** "Our head of engineering wanted to build our own agent framework instead of using an
   existing one, to avoid lock-in."
2. **Task:** "I was the architect for the first two agent products and thought this would delay both
   by months."
3. **Action:** "I asked to understand the lock-in worry first: it was about the model provider, not
   the framework. I wrote a two-page comparison with a small spike: the same agent on our own loop and
   on an open-source framework, measuring effort and what we would lose. I proposed a thin interface
   for model calls so we could switch providers, while using the framework for the rest. I presented
   it privately before the team meeting."
4. **Result:** "We used the framework with our own model gateway. The first product shipped in seven
   weeks, and we later switched one workload to a different model in two days because of the
   gateway."
5. **If it had gone the other way:** "I would have committed fully and recorded my concerns in the
   decision record."

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Seeks the reason behind the decision first | Assumes the senior person is wrong |
| Uses a small experiment and data | Argues from opinion |
| Finds an option that meets both concerns | Wins or loses, nothing in between |
| Commits once the decision is made | Keeps reopening it |

**Follow-ups**

- What if they had said no after seeing your data?
- How do you disagree in a public meeting?
- When is it right to escalate?

**Go deeper:** [ADR template](../../problem-to-production/templates/adr.md)

### BH-03: The customer who wanted it yesterday
**Role:** FDE · **Level:** Core (4 to 6 years) · **Time:** 5 minutes

> **Scenario:** "Tell me about a time a customer's expectations were unrealistic. How did you manage
> them while keeping the relationship strong?"

**What the interviewer is testing:** expectation management, empathy and delivering something real.

**Model answer**

1. **Situation:** "A retail client expected our assistant to answer every product question across
   80,000 products in a month, including stock levels, which lived in a system with no API."
2. **Task:** "I was the lead engineer on site."
3. **Action:** "I asked their director what the month was for: a board meeting. We agreed what the
   board needed to see. I proposed the top 2,000 products by question volume, with stock shown only
   where we had data, and a clear 'check in store' message otherwise. I put the plan, the risks and
   the date for the full catalogue in writing, and showed weekly progress."
4. **Result:** "The board demo went well, the full catalogue followed eight weeks later, and the
   client renewed for a second use case."
5. **What I learned:** "Unrealistic deadlines usually hide a real event. Find it and meet it."

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Finds the real need behind the deadline | Says yes and misses it |
| Offers a smaller real outcome on time | Says no with nothing else |
| Puts scope and risks in writing | Relies on verbal agreements |
| Shows the relationship outcome | Only talks about the technology |

**Follow-ups**

- What if the director had refused any reduction in scope?
- How did you tell your own manager?
- What did you put in the weekly update?

**Go deeper:** [FD-06: from demo to production in two weeks](08-fde-customer-scenarios.md#fd-06-from-demo-to-production-in-two-weeks)

### BH-04: Leading without authority
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 5 minutes

> **Scenario:** "Tell me about a time you got several teams to adopt a standard or platform that you did
> not have authority to impose."

**What the interviewer is testing:** influence across teams, making the right path the easy path.

**Model answer**

1. **Situation:** "Five teams were building agents, each with its own way of calling models, logging
   and handling secrets. Two had leaked API keys into logs."
2. **Task:** "As the AI architect, I wanted one gateway for model calls with logging, budgets and
   redaction, but I managed none of these teams."
3. **Action:** "I interviewed each team about their pain: cost surprises and rate limits came up most.
   I built the gateway with the first team that volunteered, solving their rate-limit problem. I made
   it a one-line change to adopt, wrote a migration guide, and showed every team their cost dashboard,
   which only worked through the gateway. I agreed with the security team that new projects would use
   it by default."
4. **Result:** "Four of five teams moved within a quarter; the last joined when it needed budgets. Key
   leaks in logs stopped, and we cut model spend by 22% with caching at the gateway."
5. **What I learned:** "Solve their problem first; your standard comes along with it."

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Starts from other teams' problems | Writes a policy and expects compliance |
| Starts with one willing team | Tries to convert everyone at once |
| Makes adoption cheap and the benefit visible | Adds work for other teams |
| Measures adoption and impact | Declares success at launch |

**Follow-ups**

- What did you do about the team that refused?
- How did you keep the platform from becoming a bottleneck?
- What would you do differently?

**Go deeper:** [AR-05: an MCP platform for thirty teams](01-agent-architecture.md#ar-05-an-mcp-platform-for-thirty-teams)

### BH-05: A hard trade-off under pressure
**Role:** Architect, FDE · **Level:** Senior (6 to 8 years) · **Time:** 5 minutes

> **Scenario:** "Tell me about a time you had to choose between shipping on time and doing something
> properly. What did you decide and why?"

**What the interviewer is testing:** judgement about which corners can be cut, and transparency.

**Model answer**

1. **Situation:** "Two days before launching a claims-triage assistant, our red-team test found that a
   crafted claim document could make the agent mark a claim 'urgent' and skip review."
2. **Task:** "I was the technical lead and had to recommend launch or delay."
3. **Action:** "I separated what could wait from what could not. The prompt injection risk could not:
   it changed money decisions. Formatting issues and two minor features could. I proposed launching on
   time with one change: the agent could suggest urgency but a person confirmed it, enforced in code.
   I told the sponsor exactly what we were shipping and the plan to remove the extra review once
   defences passed our tests."
4. **Result:** "We launched on time. Three weeks later, with content isolation and tests in place, we
   removed manual confirmation for low-value claims."
5. **What I learned:** "Delay is not the only safe choice; narrowing what the system can do often is."

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Separates real risks from nice-to-haves | Treats everything as a blocker |
| Finds a way to ship safely | Ships with a known serious risk |
| Tells stakeholders exactly what is shipping | Hides the issue |
| Has a plan to remove the temporary control | Leaves workarounds forever |

**Follow-ups**

- What would have made you recommend a delay?
- How did you enforce the control "in code"?
- How did the team feel about it?

**Go deeper:** [SG-01: indirect prompt injection](04-security-and-guardrails.md#sg-01-the-email-that-told-the-assistant-what-to-do)

### BH-06: Why this role?
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 5 minutes

> **Scenario:** "Why do you want to be a forward deployed engineer (or an AI architect) rather than a
> product engineer? What will you find hardest?"

**What the interviewer is testing:** self-awareness and a realistic picture of the job.

**Model answer**

1. **Show you know the job.** For an FDE: working on site or closely with customers, a mix of
   engineering, discovery and stakeholder work, travel, ambiguous problems, and feeding what you learn
   back to product. For an architect: owning the design across teams, trade-offs, reviews and
   standards, and writing more than coding.
2. **Connect it to evidence from your past.** "In my last role I enjoyed the two months I spent at the
   client more than any other part, and the client renewed because of how we worked together."
3. **Name a real difficulty and how you handle it.** "Context switching between customers is hard for
   me. I keep a decision log per customer and block time for deep work."
4. **Say what you want to learn** in the role.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Describes the real day-to-day of the role | "I like AI and talking to people" |
| Backs it with specific past experience | Generic enthusiasm |
| Names a real weakness and a habit that helps | "I work too hard" |
| Shows curiosity about the team's customers | Asks only about salary and title |

**Follow-ups**

- How do you feel about travelling 30 to 50% of the time?
- What would you do in your first 90 days?
- What kind of customer would you find hardest?

**Go deeper:** [Mock interview guide](../mock-interview-guide.md)
