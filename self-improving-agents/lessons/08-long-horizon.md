# Lesson 8: Long-horizon tasks

> **Goal:** explain why small per-step error rates sink long tasks, and read a "50% time horizon" or a pairwise win rate critically.

![Long-horizon tasks](../assets/08-long-horizon.svg)

## The idea in one minute

A long task is many steps, and **every** step must go right. Per-step reliability compounds: 99% per step finishes a 68-step task only half the time. That is why agents that ace short benchmarks stall on real work, and why the checks and repairs of lessons 3 and 4 matter more as tasks get longer.

Two ways to measure agents on real work:

- **Time horizon:** give tasks of known length (how long a skilled person takes) and fit success against log(length). The length at which the agent succeeds 50% of the time is its **50% time horizon**.
- **Pairwise grading:** experts compare the agent's deliverable with a professional's, side by side and blind. Report the **win rate**, a tie counting half.

## The formulas, piece by piece

**P(all n steps) = pⁿ**  and  **max steps at target = floor(log(target) / log(p))**

**P(success) = sigmoid(a · log₂(minutes) + b); 50% horizon = 2^(−b / a) minutes**

| Per step | 10 steps | 50 steps | Steps for 50% |
|---|---|---|---|
| 99.9% | 99.0% | 95.1% | 692 |
| 99% | 90.4% | 60.5% | 68 |
| 95% | 59.9% | 7.7% | 13 |
| 90% | 34.9% | 0.5% | 6 |

## Worked example

Lab 8 fits two invented agents. "Agent 2025": a = −0.95, b = 4.70, so its 50% horizon is 2^(4.70 / 0.95) ≈ **31 minutes**. "Agent 2026": about **88 minutes**. Both still fail most four-hour tasks.

Twelve blind comparisons against a professional: 4 wins, 2 ties, 6 losses, so a win rate of (4 + 1) / 12 = **42%**.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Scoping agent work** | Hand an agent tasks inside its horizon; break longer work into checked pieces |
| **Designing for reliability** | Raise per-step reliability with checks and repairs; add checkpoints so a failure does not restart the whole task |
| **Evaluating vendors and models** | Ask for success on whole tasks from *your* work, by length, not a single benchmark score |
| **Grading open-ended work** | Use blind pairwise comparison with a rubric when there is no single right answer |

## Pitfalls

- **Quoting a horizon as if it were universal.** It depends on the task mix, the success bar and the tools allowed.
- **Grading steps instead of outcomes.** A task with every step "plausible" can still fail.
- **Ignoring the 80% horizon.** For work you rely on, the length the agent finishes 80% of the time is much shorter than the 50% one.

## In Python

```python
import math
def chain_success(p, n):       return p ** n
def max_steps(p, target):      return math.floor(math.log(target) / math.log(p))
def horizon_minutes(a, b):     return 2 ** (-b / a)
```

## In the lab

[Lab 8](../labs/README.md#lab-8-long-horizon-tasks) prints the compounding table, fits a time horizon for two agents by gradient descent, and computes a pairwise win rate. The exercise asks you to write `chain_success()`, `max_steps()`, `horizon_minutes()` and `win_rate()`.

## From the course

CS329A's session on agentic evaluations and long-horizon tasks reads *Measuring AI Ability to Complete Long Tasks* (METR's time-horizon method), *GDPval: Evaluating AI Model Performance on Real-World Economically Valuable Tasks* (expert pairwise grading) and *DeepScholar-Bench*. METR reported that frontier models' 50% time horizon had been doubling roughly every seven months; check their latest report before you quote a figure.

## Check yourself

1. A 20-step task with 97% per step. Roughly how often does it finish?
2. Why fit success against log₂(minutes)?
3. An agent's win rate is 50% against professionals. Can you replace the professionals?

<details><summary>Answers</summary>

1. 0.97²⁰ ≈ 54%.
2. Task lengths span minutes to days; success falls off with each doubling of length more evenly than with each added minute.
3. Not from that number alone. It says the agent's work is as often preferred as not on those tasks. Check the losses (how bad are they?), the cost of mistakes, and the tasks that were not in the set.

</details>
