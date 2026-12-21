# Trainer guide

For a trainer teaching IT professionals who build or review agentic AI systems. No API keys, no installs: every lab runs on any laptop with Python 3.10 or newer in under a second, so the whole room can follow along on their own machines. Nothing here needs more than a Claude Pro plan; the optional live demos use claude.ai or Claude Code.

## Before the session

1. Run the pre-flight from the repository root: `python3 self-improving-agents/run_all_checks.py`. Every line should say `PASS` (the Mermaid check may say `SKIP`).
2. Ask learners to run `python3 self-improving-agents/labs/lab01_repeated_sampling.py` before the day.
3. Open the [visual guide](visual-guide.md) in a browser. The pictures animate on GitHub and in any browser; put the [poster](assets/self-improving-poster.svg) on screen as people arrive, and use the [loop map](assets/self-improving-loop.svg) to open the day.
4. Prepare one live example: a question Claude sometimes gets wrong (a tricky date or unit conversion works well), to ask in five new chats during lesson 1.

## Timing (one day, about 7 hours)

| Time | Block | Material | Notes |
|---|---|---|---|
| 0:00 | Opening | The loop map | "A model call is a sample, not an answer." Ask who already retries failed calls, and how they pick |
| 0:15 | Lesson 1 and lab 1 | Repeated sampling | Ask your prepared question in five new chats live; count the right answers. Then the formula |
| 0:55 | Lesson 2 and lab 2 | Choosing the answer | Ask the room to predict the vote on T7 before running step 1 |
| 1:40 | Break | | |
| 1:50 | Lesson 3 and lab 3 | Weak verifiers | The type-check row is the teaching moment: a check that passes everything is worth nothing |
| 2:35 | Lesson 4 and lab 4 | Learning from feedback | Run step 3 with `--tests "LLM judge"` live |
| 3:15 | Lunch | | |
| 4:05 | Lesson 5 and lab 5 | Planning as search | Draw the tree on the board first; let tables pick a path before revealing rewards |
| 4:45 | Lesson 6 and lab 6 | Self-improvement loops | Ask at which generation they would have stopped the loop |
| 5:25 | Break | | |
| 5:35 | Lessons 7 and 8, labs 7 and 8 | Memory, long-horizon tasks | Teach as one story: long work overflows the context and compounds errors |
| 6:20 | Lab 9 | The compute budget | Pairs write a policy for a coding agent in their own team and defend the cap |
| 6:50 | Quiz and close | [quiz.md](quiz.md) | Questions 3, 5, 6, 12, 17 and 22 make a good 10-minute round |

**Three sessions of 2.5 hours:** lessons 1 to 3 with labs; lessons 4 to 6 with labs; lessons 7 and 8 and lab 9. **A 90-minute taster:** lessons 1, 2 and 6 with their labs.

## Teaching moments

- **Coverage is not accuracy.** T8 reaches 92% coverage at 64 attempts, yet the best picker ships right 55% of the time. Ask: "Which number would your vendor quote?"
- **More votes, more wrong.** On T7 the vote is right 0% of the time at k = 64. A common misconception wins every election.
- **A 98% check that is worth nothing.** The type check passes 98% of right answers and 60% of wrong ones; its pass adds 0.49 to the log-odds. Engineers often trust "it compiles" more than they should.
- **The tests were fooled.** In lab 4, 6.7% of loops ship a wrong fix that passed the tests. Ask what in their own test suites lets that happen.
- **disable TLS check.** A plan can look good and be unsafe. The value model is a guess; policy is a check.
- **The human score falls while the judge score rises.** Lab 6 step 2 is the clearest picture of Goodhart's law most people will see. Link it to their own KPIs.
- **99% per step, 68 steps.** Most people think 99% is "basically reliable". It finishes a 68-step task half the time.

## Likely questions

| Question | Short answer |
|---|---|
| Is the model in the labs real? | No. It is a seeded simulation with a chance of being right per task and per check, so the numbers are the same on every laptop. The maths is the same with a real model; try lesson 1 live in claude.ai |
| Does Claude do this internally? | This module describes general methods from public research and how to use them around any model. It does not describe any vendor's internal details. Agent tools such as Claude Code do run the act, observe and repair loop of lesson 4 in the open |
| Isn't this just "retry until it works"? | Retrying is lesson 1. The rest is knowing which attempt to trust (2, 3), making retries smarter (4, 5), not learning the wrong lesson (6), and measuring honestly (8) |
| Do we need reinforcement learning? | Not to use these ideas. The course this module follows also covers training with reinforcement learning; that is for model builders, and out of scope here |
| Is the Stanford course worth watching? | Yes, for depth: it is a research seminar with readings. Its public site lists every paper; see [sources](sources.md) |
| A post on X says someone built an agent in 20 minutes and sold it to Anthropic for $100k, and that this was shown at Stanford. True? | We found no record of it. The course's public schedule lists no such talk, and the identical caption has been posted by other accounts and rated false by a fact-checking site. Building a small agent in 20 minutes is realistic; the sale is not supported. Use it to teach checking sources, like lesson 3 |

## Five-minute live demo

```bash
cd self-improving-agents/labs
python3 lab02_choosing_the_answer.py | head -6      # the vote misses the right answer
python3 lab06_self_improvement.py | sed -n 13,30p   # judge up, human down
python3 lab09_compute_budget.py | tail -10          # stop on pass halves the cost
```

## Assessment

- **Formative:** `python3 check.py all` in labs/ (each learner's exercises), and the checkpoint questions in pairs.
- **Summative:** the 24-question [quiz](quiz.md); a pass is 19 or more.
- **Applied:** in lab 9, each pair writes a one-paragraph policy for a coding or helpdesk agent in their own team (attempts, the check that decides, the cap, the hand-over, what is logged) and defends it.
