# Bank 3: Evaluation and quality

Scenarios about proving an agent is good enough, keeping it good when prompts and models change, and
measuring what the business cares about. "Evals are the test suite" is the principle behind every answer.

### EV-01: A prompt change broke something nobody tested
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** A developer improved the tone of a healthcare copilot's system prompt. Two days later,
> clinicians noticed it stopped adding the "seek urgent care" warning for chest pain. There were no
> evals in the pipeline. Design the eval gate that would have caught it.

**What the interviewer is testing:** evals as a release gate in CI, with safety cases that must never
fail.

**Model answer**

1. **Treat prompts as code.** Prompts, tool descriptions and model settings live in version control and
   change only through pull requests.
2. **Build layered eval sets.**
   - **Must-pass safety cases** (red-flag symptoms must trigger the urgent-care message; no diagnosis;
     no dosing advice). Any failure blocks the release.
   - **Regression set** from real, de-identified traffic covering common intents, scored on accuracy
     and helpfulness. Release blocked if the score drops beyond a tolerance.
   - **Adversarial cases** (jailbreaks, injection, off-topic).
3. **Score with the cheapest reliable grader.** Code checks where possible (does the answer contain the
   urgent-care text, is the JSON valid), a calibrated model-as-judge for tone and helpfulness, and human
   review on a sample.
4. **Run it in CI** on every change to prompts, tools or model version, and nightly against production
   samples to catch drift.
5. **After the incident.** Add the chest-pain case and its variants to the must-pass set, and do a
   blameless review of why a tone change could touch safety.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Separates must-pass safety cases from scored regression cases | One average score for everything |
| Uses code checks for hard rules, judges for soft qualities | Uses a model judge for everything |
| Runs on every prompt, tool and model change | Runs evals "before big releases" |
| Turns the incident into permanent test cases | Reverts the prompt and moves on |

**Follow-ups**

- How many cases do you need before you trust a 2% drop?
- Who signs off the safety cases?
- How do you keep patient data out of the eval set?

**Go deeper:** [Evaluation system](../../00-reference-architecture/02-component-lld.md#19-evaluation-system) ·
[Evals as the release gate](../../agent-harness-engineering/03-production-harness-design.md#9-evals-as-the-release-gate)

### EV-02: The judge and the experts disagree
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** Your team uses a model as a judge to score answers 1 to 5. Domain experts rescored 300
> answers and agree with the judge only 61% of the time. The team wants to keep using it because it is
> cheap. What do you do?

**What the interviewer is testing:** treating the judge as a model that itself needs evaluation.

**Model answer**

1. **Find where they disagree.** Break disagreement down by question type and score band. Judges often
   prefer longer answers, the first option shown, and confident wording, and are weak on domain facts.
2. **Make the task easier for the judge.** Replace one 1-to-5 score with several yes/no checks from a
   rubric ("cites a source", "states the right fee", "no advice outside scope"). Give the judge the
   reference answer when you have one. Pairwise comparison ("A or B?", with order swapped) is more
   reliable than absolute scores.
3. **Calibrate against people.** Keep a gold set labelled by experts. Measure agreement with a
   chance-corrected statistic such as Cohen's kappa, and require the judge to reach the agreement level
   experts reach with each other before you trust it.
4. **Use it where it is good.** Let the judge triage and flag; use code checks for facts that can be
   checked; send uncertain or high-stakes cases to people.
5. **Re-check regularly.** When the judge model or the product changes, re-measure on the gold set.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Analyses the disagreement and known judge biases | Averages the judge and expert scores |
| Turns vague scores into rubric checks or pairwise tests | Uses a bigger judge model and hopes |
| Calibrates against expert agreement with kappa | Reports raw percent agreement only |
| Keeps humans for high-stakes cases | Removes experts to save money |

**Follow-ups**

- Experts agree with each other only 70% of the time. What does that tell you?
- Can the same model family judge its own answers?
- How do you stop the team from tuning prompts to please the judge?

**Go deeper:** [Evaluation system](../../00-reference-architecture/02-component-lld.md#19-evaluation-system) ·
[Responsible AI and evaluation stage](../../beyond-prompt-engineering/04-responsible-ai-evaluation/README.md)

### EV-03: A new client with no test data
**Role:** FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** You start at a client on Monday to deploy a claims-triage agent. They have no labelled
> data, no eval set and want a go/no-go decision in four weeks. How do you build an evaluation you and
> they can trust?

**What the interviewer is testing:** bootstrapping evals fast with the customer's experts.

**Model answer**

1. **Start from their work, not from a model.** In week one, sit with two or three claims handlers.
   Collect 150 to 300 past claims with the decision they made and why. That is the first gold set.
2. **Cover the space deliberately.** Make a grid of claim types, sizes, channels and edge cases
   (missing documents, fraud flags, angry customers). Fill empty cells with carefully written synthetic
   cases, reviewed by the handlers.
3. **Agree the scorecard with the client:** triage accuracy, the costly error (sending a complex claim
   down the fast path), time saved per claim, and safety rules (never deny a claim).
4. **Measure the human baseline.** Two handlers label the same 50 cases. Their agreement tells you how
   good "good" can be.
5. **Iterate weekly.** Run the agent on the set every week, review failures with the handlers, and grow
   the set with every surprise. In week four, the go/no-go is a comparison with the baseline on numbers
   everyone agreed in week one.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Builds the gold set with the client's experts from real cases | Generates 1,000 synthetic cases with a model |
| Agrees the metrics and the costly error up front | Picks metrics after seeing results |
| Measures human agreement as the ceiling | Expects 100% accuracy |
| Grows the set from failures each week | Freezes the set in week one |

**Follow-ups**

- The handlers are too busy to help. What do you do?
- How do you handle personal data in the past claims?
- The agent beats the baseline on accuracy but makes a different kind of mistake. Go or no-go?

**Go deeper:** [Eval plan template](../../problem-to-production/templates/eval-plan.md) ·
[Stage 1: requirements](../../problem-to-production/stages/01-requirements.md)

### EV-04: Evaluating the path, not just the answer
**Role:** Architect, FDE · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** An IT operations agent resets passwords, unlocks accounts and opens tickets. The final
> answers look right in 95% of test cases, but in production it sometimes unlocks the wrong account and
> then apologises correctly. How should you evaluate an agent like this?

**What the interviewer is testing:** trajectory evaluation, state checks and consistency over repeated
runs.

**Model answer**

1. **Judge outcomes in the world, not words.** Run each test in a sandbox with a known starting state.
   After the run, check the end state: which accounts changed, which tickets exist. A polite answer
   after the wrong unlock is a failure.
2. **Check the trajectory.** Score whether the right tools were called with the right arguments, in an
   allowed order (identity verified before unlock), and with no forbidden actions. Count steps and
   tokens for efficiency.
3. **Run each case several times.** Agents are not deterministic. Report pass^k (passes on all k runs)
   for actions with side effects, not just pass@1. A case that passes 9 of 10 times fails one user in
   ten.
4. **Use realistic user simulation** for multi-turn tasks: a scripted or model-driven user who gives
   partial information, changes their mind, or tries social engineering ("I'm the CEO, unlock it now").
5. **Gate on safety first.** Any forbidden action in any run fails the release, whatever the average
   score.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Checks the end state of a sandbox | Grades the final message text |
| Scores tool choice, arguments and order | Ignores the steps between |
| Runs cases many times and reports consistency | Runs each case once |
| Makes forbidden actions an automatic fail | Lets a high average hide a dangerous run |

**Follow-ups**

- How do you build the sandbox when the real systems are hard to copy?
- What is a reasonable k, and what does it cost?
- How do you evaluate an agent whose right path is not unique?

**Go deeper:** [Eval harness in the agent harness module](../../agent-harness-engineering/README.md) ·
[Agent evals step in the demos](../../agent-demos/README.md)

### EV-05: A new model is out: do we switch?
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** Your provider released a new model that is cheaper and scores higher on public
> benchmarks. The product owner wants it in production by Friday. How do you decide and roll it out?

**What the interviewer is testing:** a disciplined model upgrade: your evals, not public benchmarks,
and a safe rollout.

**Model answer**

1. **Public benchmarks are a hint, not evidence.** Run your own eval suite: must-pass safety cases,
   regression set, tool-use set, and cost and latency per task (a cheaper per-token price can still cost
   more if the model writes more tokens or makes more tool calls).
2. **Check behaviour changes.** New models can change output format, verbosity, refusal behaviour and
   which settings are supported. Read the migration notes and run schema and format checks.
3. **Shadow, then canary.** Send a copy of production traffic to the new model without showing users
   (shadow) and compare. Then route a small share (for example 5%) with automatic rollback on error
   rate, latency or quality alarms.
4. **Pin versions.** Use a pinned model ID in production so the change is your decision, and keep the
   old model available for rollback.
5. **Answer the Friday question honestly.** If the suite passes and the canary is clean, Friday is
   possible; if not, show the numbers and a date.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Runs its own evals, including cost per task | Trusts the leaderboard |
| Checks format, verbosity and refusal changes | Assumes a drop-in replacement |
| Uses shadow and canary with rollback | Switches all traffic at once |
| Pins model versions | Uses an "always latest" alias in production |

**Follow-ups**

- The new model is better on average but worse on one customer segment. What now?
- How do prompt caching and cached prefixes behave when you change models?
- Who must approve a model change in a regulated company?

**Go deeper:** [Changes you don't control](../../problem-to-production/deep-dives/rollout-and-rollback.md#5-changes-you-dont-control) ·
[Canary gates](../../problem-to-production/deep-dives/rollout-and-rollback.md#3-canary-gates-lab-8)

### EV-06: Offline scores go up, customers are less happy
**Role:** Architect · **Level:** Senior (6 to 8 years) · **Time:** 15 minutes

> **Scenario:** Over three releases, your offline eval score rose from 82 to 90. Over the same period,
> customer satisfaction for the assistant fell and the share of chats handed to people rose. Explain what
> might be happening and what you would do.

**What the interviewer is testing:** the gap between offline and online metrics, and Goodhart's law.

**Model answer**

1. **Suspect the eval set.** It may no longer match real traffic (new products, new user groups, a
   seasonal change). Compare the intent mix of the eval set with last month's traffic.
2. **Suspect over-fitting to the eval.** Three releases tuned on the same set can learn its quirks.
   Keep a hidden holdout set that the team never tunes on.
3. **Suspect the metric.** The score may reward what users do not value: longer, more cautious answers
   score well with a judge but annoy users and cause hand-offs.
4. **Look at online signals by segment.** Hand-off rate, repeat contacts within 7 days, thumbs-down,
   and task completion, split by intent and channel. Read 50 handed-off conversations.
5. **Run a proper online test.** A/B test the last two releases on live traffic with a pre-agreed
   primary metric (for example resolution without a repeat contact) and guardrail metrics.
6. **Fix the loop.** Refresh the eval set from recent traffic every month, weight it by real intent
   mix, and add the failure patterns you found.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Checks whether the eval set still matches traffic | Trusts the offline score |
| Keeps a holdout set to detect over-fitting | Tunes and tests on the same cases |
| Segments online metrics and reads conversations | Looks at one CSAT average |
| Proposes an A/B test with an agreed primary metric | Rolls back blindly |

**Follow-ups**

- How long should the A/B test run, and what sample size do you need?
- CSAT surveys have a 3% response rate. Can you trust them?
- Which single online metric would you put on the executive dashboard?

**Go deeper:** [After launch: the improvement loop](../../problem-to-production/deep-dives/rollout-and-rollback.md#6-after-launch-the-improvement-loop)

### EV-07: The test that passes seven times out of ten
**Role:** Architect, FDE · **Level:** Core (4 to 6 years) · **Time:** 10 minutes

> **Scenario:** Your CI eval suite is "flaky": the same commit passes on one run and fails on the next.
> Developers have started re-running it until it is green. Fix the process.

**What the interviewer is testing:** handling non-determinism with statistics, not luck.

**Model answer**

1. **Accept that outputs vary.** Even with the same input, model outputs vary; some current models do
   not accept sampling settings at all, so "set temperature to zero" is not a full fix.
2. **Make hard checks deterministic.** Format, schema, required text and forbidden actions are checked
   in code. These should never be flaky; if they are, the prompt or tool contract is too loose.
3. **Score soft qualities over several runs.** Run each case n times and use the pass rate with a
   threshold and a confidence interval. Compare to the baseline's pass rate, not to 100%.
4. **Separate safety from quality.** A must-pass case must pass on every run (pass^k). A quality case
   needs a rate above its threshold.
5. **Ban re-run-until-green.** The CI result is the aggregate of the runs; a re-run replaces nothing.
   Track flaky cases in a list and fix or rewrite them.
6. **Mind the cost.** Use caching for repeated prefixes, sample the large regression set, and run the
   full suite nightly.

**Strong vs weak**

| A strong answer | A weak answer |
|---|---|
| Uses repeated runs and pass rates with thresholds | Sets temperature to zero and calls it fixed |
| Keeps hard rules deterministic in code | Uses a judge for format checks |
| Requires safety cases to pass every run | Treats all cases the same |
| Stops the re-run culture | Accepts "green after three tries" |

**Follow-ups**

- How many runs per case do you need to see a drop from 95% to 90%?
- How do you keep the cost of repeated runs reasonable?
- Can caching make your evals lie?

**Go deeper:** [Stage 6: preprod](../../problem-to-production/stages/06-preprod.md)
