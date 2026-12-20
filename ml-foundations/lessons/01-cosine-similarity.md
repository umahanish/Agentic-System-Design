# Lesson 1: Cosine similarity

> **Goal:** explain why two pieces of text are "close", compute the score that RAG retrieval and a semantic cache rank by, and choose a sensible threshold.

![Cosine similarity](../assets/01-cosine-similarity.svg)

## The idea in one minute

An embedding model turns text into a list of numbers, a **vector**. Texts with similar meaning point in similar **directions**. Cosine similarity measures the angle between two vectors and ignores their length:

- **1.0**: same direction, same meaning.
- **0.0**: at right angles, unrelated.
- **−1.0**: opposite directions.

Length usually reflects how much text there was, not what it means. That is why "refund" and "please refund my refund for the double refund" should score close to 1, and why cosine, not straight-line distance, is the default for text.

## The formula, piece by piece

**cos θ = (a · b) / (‖a‖ ‖b‖)**

| Symbol | Means | How to compute |
|---|---|---|
| a · b | Dot product | Multiply matching elements and add: a₁b₁ + a₂b₂ + … |
| ‖a‖ | Length (norm) of a | √(a · a) |
| θ | Angle between a and b | acos(cos θ) |

Dividing by the two lengths is what removes length from the score.

## Worked example

a = (3, 4) and b = (4, 3).

1. a · b = 3×4 + 4×3 = **24**
2. ‖a‖ = √(9 + 16) = 5 and ‖b‖ = 5, so ‖a‖ ‖b‖ = **25**
3. cos θ = 24 / 25 = **0.96**, an angle of about 16°.

Now a = (1, 1) and b = (10, 10). Their straight-line distance is 12.7, but cos θ = 20 / 20 = **1.0**. Same direction, same meaning.

## Where it shows up in agentic systems

| Use | How cosine is used |
|---|---|
| **RAG retrieval** | Embed the question, rank every chunk by cosine, put the top *k* above a minimum score into the prompt. Lab 1 retrieves the refund article at 0.99 for "I want my money back for a double charge". |
| **Semantic cache** | If a new question scores 0.9 or more against a cached question, return the cached answer and skip the model call. The [reference architecture](../../00-reference-architecture/README.md) puts this cache in front of the model router. |
| **Tool and example selection** | Pick the few tools or few-shot examples whose descriptions are closest to the request, so the prompt stays small. |
| **Duplicate and drift detection** | Group near-identical tickets; compare this week's questions with last month's (see lesson 3). |
| **Evaluation** | Score how close an answer is to a reference answer (a rough signal, never the only one). |

## Pitfalls

- **A threshold is a business decision.** Too low and the hotel-refund question gets the card-refund answer (lab 1, step 4 scores them 0.52). Tune it on real pairs you have labelled.
- **Top *k* without a floor adds noise.** The third result for the refund question scores 0.06. It costs tokens and can mislead the model.
- **Scores are only comparable within one embedding model.** A 0.8 from one model is not a 0.8 from another. Re-tune thresholds when you change models.
- **Normalised vectors make dot product equal cosine.** Many vector databases store unit vectors and use the dot product because it is faster.

## In numpy and scikit-learn

```python
import numpy as np
cos = a @ b / (np.linalg.norm(a) * np.linalg.norm(b))

from sklearn.metrics.pairwise import cosine_similarity
scores = cosine_similarity([query_vec], doc_matrix)[0]   # one score per document
```

## In the lab

[Lab 1](../labs/README.md#lab-1-cosine-similarity) computes cosine by hand, embeds text into nine named dimensions, retrieves knowledge-base articles and runs a semantic cache. The exercise asks you to write `dot()`, `norm()`, `cosine()` and `top_k()`.

## Check yourself

1. Two vectors have cosine 0. What does that say about the texts?
2. Why does a semantic cache use a high threshold such as 0.9 and not 0.5?
3. Your retrieval returns five chunks, but only two are relevant. What two settings do you look at?

<details><summary>Answers</summary>

1. They share no direction: in the embedding's view they are unrelated.
2. A wrong cache hit serves a confidently wrong answer with no model call to catch it. A miss only costs one normal call. The cost of a false hit is higher, so the bar is higher.
3. The number of chunks *k* and the minimum score. Also check that the chunks are small and focused enough to embed one idea each.

</details>
