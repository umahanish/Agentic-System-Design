# Lesson 6: Binary entropy and cross-entropy

> **Goal:** measure how unsure a probability distribution is, use it to decide when an agent should ask, and read the loss that LLMs are trained on.

![Binary entropy](../assets/06-binary-entropy.svg)

## The idea in one minute

**Entropy** measures uncertainty in **bits**. A sure outcome has 0 bits. A fair coin has 1 bit: you need one yes-or-no answer to learn the result. Four equally likely outcomes have 2 bits.

**Cross-entropy** measures surprise when the true answer arrives: −log₂ of the probability the model gave it. Confident and right costs almost nothing; confident and wrong costs a lot. Every LLM is pre-trained by making this number small on the next token.

## The formula, piece by piece

**H = −Σ_c p_c log₂ p_c** (sum over the possible outcomes c)

For a yes-or-no outcome with P(yes) = p:

**H(p) = −p log₂ p − (1 − p) log₂ (1 − p)**

| p | H(p) in bits | Reads as |
|---|---|---|
| 0 or 1 | 0 | Sure |
| 0.1 or 0.9 | 0.47 | Fairly sure |
| 0.25 or 0.75 | 0.81 | Unsure |
| 0.5 | 1.00 | No idea |

A term with p = 0 counts as 0 (p log p → 0 as p → 0).

**Cross-entropy** for one example whose true class is t: **−log₂ p_t**. Average it over many examples to get the loss. **Perplexity** = 2^(average bits).

## Worked example

Lab 5's sigmoid at z = 1.4 gives p = 0.802.

H(0.802) = −0.802 × log₂ 0.802 − 0.198 × log₂ 0.198 ≈ 0.255 + 0.463 = **0.72 bits**. An 80% "yes" still carries most of a bit of doubt.

A four-way router gives a ticket billing 0.48, access 0.02, hardware 0.02, shipping 0.48. Its entropy is **1.24 bits**: it cannot choose between two teams. Above a 1-bit limit, the agent asks a person.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Abstain and escalate** | Compute the entropy of a router's or classifier's probabilities. Above a limit, ask a person or a larger model instead of guessing. |
| **Ask a clarifying question** | High entropy over what the user meant is a good trigger for "Did you mean A or B?" |
| **Token log-probabilities** | Many model APIs can return per-token log-probabilities. High entropy tokens mark where an answer is shaky. |
| **Temperature** | Low temperature sharpens the next-token distribution (low entropy, repeatable); high temperature flattens it (varied). Lab 6 step 4 shows both. |
| **Training and fine-tuning** | Cross-entropy is the loss for pre-training, for fine-tuning and for most classifiers, including the logistic regression of lesson 5 (as log loss). |
| **Evaluation** | Perplexity on held-out text compares language models on the same tokenizer. |

## Pitfalls

- **Top probability alone hides doubt.** In lab 6, three tickets have "billing" as their top guess, but their entropies are 1.24, 1.72 and 2.00 bits.
- **Entropy says how unsure, not whether right.** A confidently wrong model has low entropy. Check calibration too.
- **log₂ gives bits, ln gives nats.** Libraries usually use ln for loss values. Same idea, different unit.
- **Never take log(0).** Skip zero probabilities in entropy and clip them in cross-entropy.

## In numpy and scipy

```python
import numpy as np
p = np.array([0.48, 0.02, 0.02, 0.48])
H = -(p[p > 0] * np.log2(p[p > 0])).sum()      # 1.24 bits

from scipy.stats import entropy
entropy(p, base=2)
```

## In the lab

[Lab 6](../labs/README.md#lab-6-entropy) prints the binary entropy curve, decides which router outputs need a person, computes cross-entropy for four next tokens and shows what temperature does. The exercise asks you to write `entropy()`, `binary_entropy()`, `cross_entropy_bits()` and `should_ask_person()`.

## Check yourself

1. What is the entropy of eight equally likely outcomes?
2. A model gives the right next token a probability of 0.25. What is its cross-entropy in bits?
3. Two routers both put 0.6 on "billing". Can their entropies differ?

<details><summary>Answers</summary>

1. log₂ 8 = 3 bits.
2. −log₂ 0.25 = 2 bits.
3. Yes. 0.6 / 0.4 / 0 / 0 has 0.97 bits; 0.6 / 0.2 / 0 / 0.2 has 1.37 bits. How the rest is spread matters.

</details>
