# Lesson 5: Logistic regression

> **Goal:** turn a score into a probability, train it from labelled examples, and set the decision threshold on purpose.

![Logistic regression](../assets/05-logistic-regression.svg)

## The idea in one minute

Logistic regression answers yes-or-no questions with a probability. It computes a straight-line score **z = wx + b**, then squashes z into the range 0 to 1 with the **sigmoid** function. z = 0 gives exactly 0.5; large positive z approaches 1; large negative z approaches 0.

Training finds the *w* and *b* that make the probabilities match past outcomes (by gradient descent on the log loss, lessons 6 and 9). Choosing the **threshold** that turns a probability into an action is a separate, business decision.

## The formula, piece by piece

**p = 1 / (1 + e⁻ᶻ), with z = wx + b**

| Symbol | Means | Lab 5 value |
|---|---|---|
| x | The input feature | Earlier contacts by the customer |
| w | Weight: how much each unit of x raises z | 1.104 |
| b | Bias: z when x = 0 | −2.963 |
| p | Probability of "yes" | p(this ticket needs a person) |

With many features, z = w₁x₁ + w₂x₂ + … + b. The boundary where p = 0.5 is where z = 0: here x = 2.963 / 1.104 ≈ **2.7 contacts**.

## Worked example

A customer has contacted support 3 times before.

1. z = 1.104 × 3 − 2.963 = **0.35**
2. p = 1 / (1 + e⁻⁰·³⁵) = **0.59**

At a 0.5 threshold the ticket goes to a person. At 0.7 the agent keeps it.

| Threshold | Sent to a person | Precision | Recall |
|---|---|---|---|
| 0.3 | 16 of 24 | 69% | 92% |
| 0.5 | 12 of 24 | 83% | 83% |
| 0.7 | 9 of 24 | 89% | 67% |
| 0.9 | 6 of 24 | 100% | 50% |

**Precision**: of the tickets sent to a person, how many needed one. **Recall**: of the tickets that needed a person, how many got one.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Escalation and human in the loop** | p(needs a person) from signals such as repeat contacts, sentiment and account value. Hand over at or above the threshold. |
| **Model routing** | p(this request is hard) picks a small or a large model. A wrong "easy" costs quality; a wrong "hard" costs money. |
| **Guardrail classifiers** | Many safety and injection classifiers end in a sigmoid. Their threshold sets the trade-off from lesson 4. |
| **LLM-as-judge calibration** | Fit a logistic model from a judge's score to human labels, to turn scores into probabilities you can trust. |
| **Probing LLMs** | A logistic regression on a model's internal activations ("a probe") tests what the model represents. |

## Pitfalls

- **0.5 is not a law.** Pick the threshold from the cost of each kind of mistake, and revisit it.
- **A probability is only useful if it is calibrated**: of all tickets scored 0.8, about 80% should really need a person. Check this on held-out data.
- **Correlated or unscaled features** make weights hard to read and training slow.
- **Log p with every decision**, so you can replay a new threshold over past traffic before you change it.

## In numpy and scikit-learn

```python
import numpy as np
p = 1 / (1 + np.exp(-(X @ w + b)))

from sklearn.linear_model import LogisticRegression
clf = LogisticRegression().fit(X, y)
clf.predict_proba(X_new)[:, 1]          # p(yes)
```

## In the lab

[Lab 5](../labs/README.md#lab-5-logistic-regression) prints the sigmoid, trains w and b on 24 past tickets and compares four thresholds. The exercise asks you to write a numerically stable `sigmoid()`, `predict_proba()` and `decide()`.

## Check yourself

1. What is p when z = 0, and why?
2. Lowering the threshold from 0.5 to 0.3 sends 4 more tickets to people. What do you gain?
3. Why compute e^z / (1 + e^z) for negative z instead of 1 / (1 + e^−z)?

<details><summary>Answers</summary>

1. 0.5, because e⁰ = 1 and 1 / (1 + 1) = 0.5.
2. Recall rises from 83% to 92%: fewer customers who needed a person are left with the agent. Precision falls, so people handle more tickets that did not need them.
3. For a large negative z, e^−z overflows. e^z is tiny instead, so the second form is safe.

</details>
