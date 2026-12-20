# Cheat sheet

| # | Idea | Formula | In plain words | In an agent | Library |
|---|---|---|---|---|---|
| 1 | Cosine similarity | cos θ = a·b / (‖a‖ ‖b‖) | Angle between two vectors: 1 same, 0 unrelated, −1 opposite | RAG retrieval, semantic cache, tool and example selection | `sklearn.metrics.pairwise.cosine_similarity` |
| 2 | Nearest neighbours | d(x, q) = √ Σ (xⱼ − qⱼ)²; cosine distance = 1 − cos | Label by a vote of the k closest examples | Routing by example, few-shot selection, vector search, memory recall | `sklearn.neighbors.KNeighborsClassifier` |
| 3 | PCA projection | z = vᵀ(x − μ), ‖v‖ = 1 | Describe each point by where it lands on the direction of most spread | Plot embeddings, find drift, gaps and outliers | `sklearn.decomposition.PCA` |
| 4 | Bayes' rule | P(A\|B) = P(B\|A) P(A) / P(B) | Update a prior with evidence | How far to trust a guardrail alarm; stacking checks | a few lines of Python |
| 5 | Logistic regression | p = 1 / (1 + e⁻ᶻ), z = wx + b | A straight-line score squashed into a probability | Escalation, model routing, safety classifiers | `sklearn.linear_model.LogisticRegression` |
| 6 | Entropy | H = −Σ p log₂ p; cross-entropy = −log₂ p(true) | Uncertainty in bits; surprise at the right answer | When to ask or abstain; the LLM training loss; temperature | `scipy.stats.entropy` |
| 7 | Linear regression | ŷ = wx + b; J = (1/n) Σ (ŷ − y)² | Best straight line by mean squared error | Latency, max_tokens, cost and capacity budgets | `numpy.polyfit`, `sklearn.linear_model.LinearRegression` |
| 8 | Partial derivative | ∂J/∂w = (2/n) Σ xᵢ(ŷᵢ − yᵢ); ∂J/∂b = (2/n) Σ (ŷᵢ − yᵢ) | Slope of the loss along one parameter | What autograd computes for every weight | `torch.autograd`, `jax.grad` |
| 9 | Gradient descent | θ ← θ − η ∇J(θ) | Step downhill, repeat | How routers, classifiers and LLMs are trained | `torch.optim.SGD`, `AdamW` |

## Numbers to remember

| Number | Why |
|---|---|
| cos 0.9 or more | A common starting point for a semantic cache hit. Tune it on labelled pairs |
| A retrieval floor | Keep only chunks above a minimum score; top *k* alone adds noise |
| Odd k | Avoids ties between two classes in k-NN |
| P(attack \| flag) ≈ 19% | 0.5% prior, 95% recall, 2% false positives: most alarms are false |
| 1 bit | Entropy of a fair coin; a 50/50 split between two choices |
| log₂ n bits | Entropy of n equally likely choices (2 bits for 4) |
| p = 0.5 at z = 0 | The logistic decision boundary |
| √MSE | A typical miss, back in the original unit |
| Loss rising | Learning rate too high: halve it |

## Decision rules for an agent (lab 10)

1. p(needs a person) ≥ threshold → hand over.
2. Entropy of the router > limit → ask a person or ask a clarifying question.
3. Best article cosine ≥ answer threshold → answer with the article.
4. Otherwise → route to the team with the most votes.

Log every number behind every decision.
