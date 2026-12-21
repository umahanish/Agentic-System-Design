# Lesson 3: Weak verifiers

> **Goal:** combine several imperfect checks into one confidence, and check the steps of a solution, not just its end.

![Weak verifiers](../assets/03-weak-verifiers.svg)

## The idea in one minute

Most checks are weak: unit tests miss cases, a type check passes almost anything, an LLM judge has opinions, a reward model has blind spots. Each still carries some information. Weigh each result by how much it tells you, and add them up in **log-odds**. A strong check (rarely passes wrong answers) moves the belief a lot; a loose one barely moves it.

A second idea: check **each step** (a process check), not only the final answer (an outcome check). A confident final answer can rest on one wrong step in the middle.

## The formula, piece by piece

**log-odds after = log(prior / (1 − prior)) + Σ weight(check)**

**weight = log(TPR / FPR) if it passed, log((1 − TPR) / (1 − FPR)) if it failed**

| Term | Meaning | Unit tests | Type check |
|---|---|---|---|
| TPR | Passes a right answer | 0.90 | 0.98 |
| FPR | Passes a wrong answer | 0.05 | 0.60 |
| Pass adds | log(TPR / FPR) | **+2.89** | +0.49 |
| Fail adds | log((1 − TPR) / (1 − FPR)) | −2.25 | **−3.00** |

Turn log-odds z back into a probability with 1 / (1 + e^−z). This is Bayes' rule (see [Machine Learning Foundations lesson 4](../../ml-foundations/lessons/04-bayes-rule.md)) applied once per check. It assumes the checks are independent given the truth.

## Worked example

A candidate answer, prior 30% (log-odds −0.85). Unit tests pass (+2.89 → 88.5%), type check passes (+0.49 → 92.6%), LLM judge fails (−1.32 → 77.1%), reward model passes (+1.32 → 92.6%). The judge's fail lowers the belief but does not overturn two strong passes.

Process check: a six-step refund answer ends "refund 380 QAR" with a confident last step. A step checker scores step 4, "Refund = 2 nights x 180", at 0.22: the guest used one night, so only one was unused. The right refund is 200 QAR.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Accepting an agent's output** | Combine tests, schema validation, a judge and policy checks into one score; ship above a threshold, review below it |
| **Choosing what to measure** | Measure each check's TPR and FPR on a labelled set. A check you have not measured has no weight |
| **Process checks** | Validate each tool call's arguments, each calculation and each retrieved fact as the agent goes |
| **Guardrails** | The same maths tells you how far to trust a guardrail alarm |

## Pitfalls

- **Counting votes of checks equally.** A type check pass and a unit-test pass are not worth the same.
- **Assuming independence.** Two prompts to the same model fail together; their weights do not add.
- **Only checking the end.** A right-looking final answer can hide a wrong step; a wrong final answer can come from one small slip you could repair.

## In Python

```python
import math
def weight(tpr, fpr, passed):
    return math.log(tpr / fpr) if passed else math.log((1 - tpr) / (1 - fpr))
def combine(prior, results):
    z = math.log(prior / (1 - prior)) + sum(weight(*r) for r in results)
    return 1 / (1 + math.exp(-z))
```

## In the lab

[Lab 3](../labs/README.md#lab-3-weak-verifiers) prints each check's weight, walks one candidate through four checks, compares four decision rules on 2,000 simulated candidates, and finds the first bad step. The exercise asks you to write `weight()`, `combine()` and `first_bad_step()`.

## From the course

CS329A's robust-verification session reads *Shrinking the Generation-Verification Gap with Weak Verifiers* (combining many weak checks), *Let's Verify Step by Step* (process supervision) and *Math-Shepherd* (step labels without human annotation). See [sources](../sources.md).

## Check yourself

1. A check passes 99% of right answers and 99% of wrong ones. What is a pass worth?
2. Why does a failed type check matter more than a passed one?
3. Name one step in an agent you would check as it happens.

<details><summary>Answers</summary>

1. log(0.99 / 0.99) = 0. It tells you nothing.
2. It almost never fails a right answer (TPR 0.98), so a fail is strong evidence: log(0.02 / 0.40) = −3.0. A pass happens to most wrong answers too.
3. For example: the arguments of a payment tool call, a calculated amount, or that a quoted policy really is in the retrieved document.

</details>
