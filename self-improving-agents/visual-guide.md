# Visual guide

Every picture in this module in one place, with a text equivalent for slides and screen readers. The pictures animate on GitHub and in any browser. Regenerate them with `python3 self-improving-agents/tools/gen_visuals.py`.

## Repeated sampling

![Repeated sampling](assets/01-repeated-sampling.svg)

**In words:** Coverage against attempts (1 to 64, doubling) for one-attempt success rates of 0.55, 0.25, 0.10 and 0.04; side bars show attempts each lab task needs for 90% coverage, from 2 (easy) to 57 (hardest).

## Choosing the answer

![Choosing the answer](assets/02-choosing-the-answer.svg)

**In words:** For four tasks at 64 attempts: how often some attempt is right, how often the majority vote is right, and how often a vote among attempts that pass unit tests is right. The vote fails completely on T7 and T8.

## Weak verifiers

![Weak verifiers](assets/03-weak-verifiers.svg)

**In words:** One candidate's chance of being right after each of four checks (30%, 89%, 93%, 77% after a failed judge, 93%), and a six-step refund answer whose step 4 scores 0.22.

## Learning from feedback

![Learning from feedback](assets/04-feedback-loops.svg)

**In words:** Chance of a fix by repair round with the error message (q = 0.35) against blind retries, beside a ReAct trace: write, run tests, read the failure, fix, pass.

## Planning as search

![Planning as search](assets/05-planning-search.svg)

**In words:** A plan tree for a failing payment service. Greedy follows 'restart pods' to a reward of 0.10; a beam of width 2 reads the logs, finds the expired certificate and renews it for 1.00.

## Self-improvement loops

![Self-improvement loops](assets/06-self-improvement.svg)

**In words:** Over 12 generations an automatic judge's score rises from 3.8 to 7.4 while a careful human score peaks at 5.0 and falls to −0.3; side bars show the purity of examples kept by each check.

## Memory for agents

![Memory for agents](assets/07-agent-memory.svg)

**In words:** A 13-message chat squeezed into 60 tokens: the six oldest messages move to the archive, and recall brings back the booking reference QX7H2P when the customer asks for it.

## Long-horizon tasks

![Long-horizon tasks](assets/08-long-horizon.svg)

**In words:** Chance that every step of a task succeeds against the number of steps, for 99%, 95% and 90% per step; side bars show 50% time horizons of 31 and 88 minutes for two invented agents.

## Poster: eight ideas, one picture each

![Self-improving agents: eight ideas, one picture each](assets/self-improving-poster.svg)

**In words:** a one-page summary with a small version of each lesson's picture: the coverage curves, the vote against the checked pick on T7, the belief after each check, repair against blind retries, the plan tree with the greedy and beam paths, the judge and human scores parting ways, the context and archive, and compounding per-step reliability.

## How an agent improves itself at run time

![How an agent improves itself at run time](assets/self-improving-loop.svg)

**In words:** Ten steps: attempt, check, pick, repair, plan, remember, learn, evaluate, budget, ship, each naming its lesson.
