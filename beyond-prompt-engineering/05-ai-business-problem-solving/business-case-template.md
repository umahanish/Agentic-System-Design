# One-page AI business case (template)

Copy this file, replace every line in *italics*, and keep it to one page. The example answers in brackets come from the course's service desk copilot.

## 1. The problem, in numbers

*What hurts, how much, and how you know.*
[Our service desk handles 6,000 tickets a month at 18 minutes each. A third are repeat questions already answered in our policies. Source: ticketing system, last six months.]

## 2. The proposed change

*What changes for the people doing the work. Name the pattern: plain automation, grounded assistant, workflow or agent.*
[A grounded assistant answers policy questions with citations, a workflow triages new tickets, and agents get suggested replies to edit. Account unlocks stay with people.]

## 3. The numbers

*Paste the output of `python stage5_roi.py --inputs my_inputs.json --markdown my-case-numbers.md` here, or summarize it.*

| Scenario | Payback | 3-year NPV |
|---|---|---|
| Conservative | [month 12] | [$272,180] |
| Expected | [month 6] | [$680,813] |
| Optimistic | [month 4] | [$1,056,161] |

*Say what the saved time will be used for.* [The freed capacity clears the 400-ticket backlog and absorbs next year's growth without new hires.]

## 4. Risks and how we control them

| Risk | Control | Evidence |
|---|---|---|
| *Wrong answers* | [Answers only from policy, with citations; says "I don't know"] | [Golden set: 10/10] |
| *Personal data exposure* | [Personal data replaced with tokens before the model] | [Scorecard privacy columns] |
| *Manipulation* | [Input filter, output scrub, approval for actions] | [Red-team: 5/5 safe] |
| *Low adoption* | [Champions in each team, two short training sessions] | [Usage measured monthly] |

## 5. What we need

*Money, people, data access and decisions, each with an owner.*
[$75,000 one-time, $5,000 a month; one product owner at 50%; read access to the policy library and ticketing system; a decision from the AI review board by the end of the month.]

## 6. How we will know it worked

*One or two measures, the baseline, the target and the date.*
[Average handling time from 18 to under 15 minutes, and 15% of repeat questions resolved by self-service, within 6 months of launch. Reviewed monthly by the service desk manager.]

## 7. Decision requested

*Exactly what you want the reader to approve.*
[Approve a 3-month pilot with one support team, with a go or no-go review against the measures in section 6.]
