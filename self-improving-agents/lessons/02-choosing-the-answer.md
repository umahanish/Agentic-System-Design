# Lesson 2: Choosing the answer

> **Goal:** explain why picking the right attempt is harder than generating one, and choose between a majority vote and a check.

![Choosing the answer](../assets/02-choosing-the-answer.svg)

## The idea in one minute

Lesson 1 made many attempts. Now you must ship one. Two common ways:

- **Majority vote** (also called self-consistency): ship the most common answer. No extra tool needed.
- **Vote among the attempts that pass a check**: run tests, a type check or a judge, and vote only among the attempts that pass.

The difference between coverage (some attempt was right) and how often your picker is right is the **generation-verification gap**. On hard tasks it can be most of the value you paid for.

## The rule, piece by piece

**pick = majority vote among the attempts that pass the check; if none pass, vote among all**

| Situation | What happens |
|---|---|
| Right answer is the most common | Vote works; the check adds little |
| Many attempts make the **same** mistake | Vote ships the mistake, every time, and more attempts make it surer |
| A strict check (rarely passes wrong answers) | Recovers most of the gap |
| A loose check (passes many wrong answers) | Wrong answers that pass outnumber the right one; the vote among them is wrong |

The check's **false-pass rate** sets the ceiling. With 64 attempts at a task that is right 4% of the time, about 2.6 attempts are right and 61 are wrong. A check that passes 5% of wrong answers lets about 3 of them through: the right answer now competes with them in the vote.

## Worked example

Eight attempts at "fix the time-zone bug in rebooking", right 10% of the time: `W1, W1, W1, W1, OK, W1, W1, W1`. The vote ships W1. The unit tests pass OK (90% of the time) and fail W1 (95% of the time), so the vote among passing attempts ships **OK**.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Coding agents** | Generate several patches, run the test suite, ship one that passes |
| **Structured extraction** | Vote on each field across attempts; validate with a schema |
| **Answers without a checker** | A majority vote is better than one sample for questions with one short right answer, as long as mistakes are spread out |
| **Escalation** | When no attempt passes, hand over to a person instead of shipping the vote |

## Pitfalls

- **Trusting the vote on hard tasks.** A common misconception becomes the majority.
- **A check that passes almost everything.** A type check or "looks plausible" judge adds little information (lesson 3).
- **Measuring coverage and calling it accuracy.** Report what your picker ships.

## In Python

```python
from collections import Counter
def majority_vote(answers):
    counts = Counter(answers); top = max(counts.values())
    return next(a for a in answers if counts[a] == top)
def pick_with_check(answers, passed):
    kept = [a for a, ok in zip(answers, passed) if ok]
    return majority_vote(kept or answers)
```

## In the lab

[Lab 2](../labs/README.md#lab-2-choosing-the-answer) shows the vote failing on a common mistake, compares coverage, vote and checked pick on four tasks, and swaps in each of four checks. The exercise asks you to write `majority_vote()`, `pick_with_check()` and `selection_gap()`.

## From the course

CS329A's session on robust verification reads *Shrinking the Generation-Verification Gap with Weak Verifiers* and *Training Verifiers to Solve Math Word Problems*. Its software-engineering session reads *CodeMonkeys: Scaling Test-Time Compute for Software Engineering*, which pairs many attempts with tests to choose among them.

## Check yourself

1. Why can making more attempts make a majority vote *more* confident in a wrong answer?
2. Your check passes 99% of right answers and 30% of wrong ones. Is that a good check for a hard task?
3. What should an agent do when no attempt passes the check?

<details><summary>Answers</summary>

1. If most wrong attempts share one mistake, more attempts add more votes for that mistake.
2. No. On a hard task most attempts are wrong, so 30% of them passing swamps the few right ones. The false-pass rate matters more than the true-pass rate.
3. Repair with the error (lesson 4), or hand over to a person. Shipping the vote of all attempts ships something nothing vouched for.

</details>
