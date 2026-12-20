# Lesson 4: Bayes' rule

> **Goal:** update a belief when evidence arrives, and explain why an accurate detector of a rare thing is still wrong most of the time it fires.

![Bayes' rule](../assets/04-bayes-rule.svg)

## The idea in one minute

You start with a belief, the **prior**: how likely something is before you look. Evidence arrives. Bayes' rule says how much to change your belief, using how likely that evidence is when the thing is true and when it is not. The result is the **posterior**.

The most useful lesson for engineers: **when the thing is rare, most alarms are false**, however good the detector sounds.

## The formula, piece by piece

**P(A | B) = P(B | A) · P(A) / P(B)**

and, by adding up the two ways B can happen,

**P(B) = P(B | A) · P(A) + P(B | not A) · (1 − P(A))**

| Term | Name | Guardrail example |
|---|---|---|
| P(A) | Prior | Share of tool results that are prompt injections |
| P(B \| A) | Likelihood, or recall | The detector flags an attack |
| P(B \| not A) | False positive rate | The detector flags a clean result |
| P(A \| B) | Posterior | A flagged result really is an attack |

## Worked example: count it as people

A prompt-injection detector checks 10,000 tool results. 0.5% are attacks. It catches 95% of attacks and wrongly flags 2% of clean results.

| | Count |
|---|---|
| Attacks | 50 |
| Attacks flagged | 0.95 × 50 = **47.5** |
| Clean results | 9,950 |
| Clean results flagged | 0.02 × 9,950 = **199** |
| All flagged | 246.5 |

P(attack | flagged) = 47.5 / 246.5 ≈ **19%**. Four out of five alarms are false.

The spam version: 3 of 30 emails are spam (10%). The word "invoice" is in 2 of the 3 spam emails and 3 of the 27 others. P(spam | "invoice") = (2/3 × 0.1) / (5/30) = **40%**: four times the prior, but far from certain.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Guardrails and alert design** | Before you let a detector block traffic, work out the posterior from the real base rate. Block only on high confidence; send other flags to a quarantine queue a person reviews. |
| **Stacking checks** | Today's posterior is tomorrow's prior. A second, independent check that also fires lifts 19% to 81% in lab 4. Correlated checks (two prompts to the same model) do not stack like this. |
| **Reading evaluation numbers** | "95% accurate" means little without the base rate. Ask for precision at your real traffic mix. |
| **Naive Bayes classifiers** | A fast, cheap baseline for spam, language or topic detection that multiplies word likelihoods. |
| **Agent reasoning** | Asking a model to state a prior and update on each tool result is a good way to prompt for calibrated answers. |

## Pitfalls

- **Confusing P(B | A) with P(A | B).** "95% of attacks are flagged" is not "95% of flags are attacks".
- **Ignoring the base rate** (base-rate neglect). The prior changes the answer more than anything else when it is small.
- **Assuming independence.** Multiplying evidence only works when the pieces of evidence are independent given the class.

## In Python

```python
def posterior(prior, recall, false_positive_rate):
    evidence = recall * prior + false_positive_rate * (1 - prior)
    return recall * prior / evidence

posterior(0.005, 0.95, 0.02)   # 0.193
```

## In the lab

[Lab 4](../labs/README.md#lab-4-bayes-rule) counts the spam example by hand, works out the guardrail posterior, sweeps the attack rate and false positive rate, and stacks two independent checks. The exercise asks you to write `evidence()`, `posterior()` and `alerts()`.

## Check yourself

1. A fraud model flags 1% of payments, and fraud is 0.1% of payments. At best, what share of flags are fraud?
2. Which helps more when attacks are rare: raising recall from 95% to 99%, or cutting false positives from 2% to 0.2%?
3. Why does a second check by the same model on the same text not lift the posterior much?

<details><summary>Answers</summary>

1. At most 0.1% / 1% = 10%, even if it catches every fraud.
2. Cutting false positives: lab 4 step 3 shows 19% rising to 71% at a 0.2% false positive rate. Recall barely moves the posterior when the prior is tiny.
3. The two results are strongly correlated: if the first was fooled, the second probably is too. Bayes' rule multiplies independent evidence only.

</details>
