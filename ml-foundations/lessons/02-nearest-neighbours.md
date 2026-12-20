# Lesson 2: Nearest neighbours

> **Goal:** label something new by the labelled examples closest to it, and know when that beats training a model.

![Nearest neighbours](../assets/02-nearest-neighbours.svg)

## The idea in one minute

**k-nearest neighbours (k-NN)** keeps every labelled example. To label a new point, it finds the *k* closest examples and lets them vote. There is no training step: add a labelled example and the next prediction already uses it.

The two choices are **k** (how many neighbours vote) and the **distance** (how "close" is measured).

## The formula, piece by piece

Euclidean distance between a point x and a query q with *n* features:

**d(x, q) = √ Σⱼ (xⱼ − qⱼ)²**

For text embeddings we use **cosine distance = 1 − cos θ** (lesson 1), because direction carries meaning and length does not.

| Choice | Small value | Large value |
|---|---|---|
| k | Follows single examples, including mislabelled ones | Smooths over noise but can be outvoted by a bigger class |
| Distance | Euclidean: right for measured quantities in the same units | Cosine: right for embeddings |

Use an odd *k* for two classes, and break ties in favour of the nearest neighbour.

## Worked example

The flat map in the picture has five billing points and five access points. The new ticket sits at (3.4, 2.6).

| Neighbour | Label | Distance |
|---|---|---|
| (4.0, 2.0) | access | 0.85 |
| (2.6, 3.8) | billing | 1.44 |
| (4.4, 1.2) | access | 1.72 |

With k = 3 the vote is access 2, billing 1, so the ticket goes to **access**.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Intent routing by example** | Embed a few hundred labelled tickets. Route a new one by its nearest neighbours. A new intent needs new examples, not a new model. |
| **Few-shot example selection** | Put the 3 most similar solved examples into the prompt instead of 3 fixed ones. |
| **Vector database search** | The "top *k*" of RAG is a nearest-neighbour search. Real systems use approximate indexes (HNSW, IVF) to search millions of vectors in milliseconds. |
| **Memory recall** | An agent's long-term memory returns the stored notes nearest to the current task. |
| **Anomaly flags** | A request far from every known example is new or unusual: log it, or send it to a person. |

## Pitfalls

- **k-NN never invents a class.** In lab 10 a phishing email is routed to the access team because there is no security example. Watch for tickets whose nearest neighbours are all far away.
- **Euclidean distance on embeddings is fooled by length.** Lab 2 step 4: "Still late" votes **billing** with Euclidean distance and **shipping** with cosine.
- **Features in different units need scaling** before Euclidean distance (minutes and dollars, for example), or the larger unit wins.
- **Every query compares against every example** unless you use an index. Fine for a few thousand, not for millions.

## In numpy and scikit-learn

```python
from sklearn.neighbors import KNeighborsClassifier
router = KNeighborsClassifier(n_neighbors=3, metric="cosine").fit(example_vecs, labels)
router.predict([embed(ticket)])
```

## In the lab

[Lab 2](../labs/README.md#lab-2-nearest-neighbours) routes tickets by their nearest labelled tickets, measures leave-one-out accuracy for k = 1, 3, 5 and 7, and compares cosine with Euclidean distance. The exercise asks you to write `euclidean()`, `majority_vote()` and `knn_predict()`.

## Check yourself

1. Why is k-NN called a "lazy" learner?
2. A support team adds a new "security" queue. What do you change in a k-NN router, and what would you change in a trained classifier?
3. When can k = 1 be a bad choice?

<details><summary>Answers</summary>

1. It does no work until a query arrives: it stores the examples and computes distances at prediction time.
2. k-NN: add labelled security examples. A trained classifier: add examples and retrain (and re-test) the model.
3. When some examples are mislabelled or unusual: one bad neighbour decides alone.

</details>
