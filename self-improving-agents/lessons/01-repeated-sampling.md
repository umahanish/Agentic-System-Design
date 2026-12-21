# Lesson 1: Repeated sampling

> **Goal:** work out how many attempts a task needs before at least one is right, and what those attempts cost.

![Repeated sampling](../assets/01-repeated-sampling.svg)

## The idea in one minute

A model call is a sample. Ask the same question again and you may get a different answer. If one attempt is right with chance **p**, then trying **k** times gives you more chances. **Coverage** is the chance that at least one of the k attempts is right.

Coverage rises fast at first, then slowly: every attempt removes the same share of the chance that is left. For hard tasks it keeps rising for hundreds of attempts, which is why spending more compute at run time (test-time compute) can beat using a bigger model.

## The formula, piece by piece

**coverage@k = 1 − (1 − p)^k**

| Term | Meaning | Coding-agent example |
|---|---|---|
| p | Chance one attempt is right | 25% of single attempts fix the flaky retry loop |
| 1 − p | Chance one attempt is wrong | 75% |
| (1 − p)^k | Chance all k attempts are wrong | 0.75^4 = 0.32 |
| 1 − (1 − p)^k | Chance at least one is right | 1 − 0.32 = **0.68** |

The attempts must be independent for the formula to hold. Real attempts are correlated (the same blind spot comes back), so real coverage grows more slowly than the formula. Raising the temperature or varying the prompt makes attempts more independent.

## Worked example

A task is solved by one attempt 25% of the time. How many attempts give 90% coverage?

1 − 0.75^k ≥ 0.9, so 0.75^k ≤ 0.1, so k ≥ log(0.1) / log(0.75) = 8.004, so **k = 9**.

At 2,000 tokens an attempt and an illustrative $15 per million tokens, that is 9 × $0.03 = **$0.27**. A task right 4% of the time needs 57 attempts ($1.71) for the same coverage.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Retries** | A retry after a failed tool call or a failed test is another sample. Budget them like any other attempt |
| **Parallel attempts (best-of-N)** | Coding agents try several patches at once and keep one that passes the tests |
| **Compute-optimal spending** | Easy tasks need one or two attempts; very hard ones may never pay back. Spend where the next attempt helps most (lab 9) |
| **Capacity planning** | Every extra attempt is tokens, latency and rate-limit headroom. See [Inference Engineering](../../inference-engineering/README.md) |

## Pitfalls

- **Coverage is not accuracy.** It counts a task as solved if *any* attempt was right. You still have to pick that attempt (lesson 2).
- **Assuming independence.** Ten attempts with the same prompt and temperature 0 are one attempt ten times.
- **Forgetting the cost per attempt.** Coverage grows slowly at the top; the last few percent can cost more than the rest.

## In Python

```python
import math
def coverage(p, k):            return 1 - (1 - p) ** k
def samples_needed(p, target): return math.ceil(math.log(1 - target) / math.log(1 - p))
samples_needed(0.25, 0.9)      # 9
```

## In the lab

[Lab 1](../labs/README.md#lab-1-repeated-sampling) prints the coverage curve, checks the formula against 400 simulated runs of eight tasks, and prices the attempts each task needs. The exercise asks you to write `coverage()`, `samples_needed()`, `attempts_cost()` and `k_for_budget()`.

## From the course

CS329A's session on test-time compute scaling reads *Large Language Monkeys: Scaling Inference Compute with Repeated Sampling* (coverage keeps rising with many samples) and *Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters* (spend more compute on harder prompts). See [sources](../sources.md).

## Check yourself

1. One attempt is right 50% of the time. What is coverage with 3 attempts?
2. Why might 20 real attempts give much less coverage than the formula predicts?
3. A task is right 1% of the time. Is best-of-N the right tool, or something else?

<details><summary>Answers</summary>

1. 1 − 0.5³ = 0.875.
2. The attempts are correlated: the same prompt and model make the same mistake. The formula assumes independent attempts.
3. Probably something else: 230 attempts for 90% coverage, and you would still need a near-perfect check to pick the right one. Break the task down, add context, or use a stronger model.

</details>
