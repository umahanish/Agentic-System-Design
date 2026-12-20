# Sources

## What this module is based on

The nine formulas are standard results found in any introductory machine learning or statistics text. The module was written to cover the nine ideas on a "Math behind machine learning" summary poster shared by the repository owner (cosine similarity, nearest neighbours, PCA projection, Bayes' rule, logistic regression, binary entropy, linear regression, partial derivative, gradient descent). The pictures, examples, datasets and text here are original: no figure or number was copied from the poster.

Further reading for learners who want the full treatment:

| Topic | Reading |
|---|---|
| All nine ideas | *An Introduction to Statistical Learning* (James, Witten, Hastie, Tibshirani), free online, chapters 2 to 4, 6 and 12 |
| Cosine, k-NN and PCA in practice | scikit-learn user guide: nearest neighbours, PCA, metrics and pairwise similarity |
| Entropy and cross-entropy | *Elements of Information Theory* (Cover and Thomas), chapter 2 |
| Gradient descent and training | *Deep Learning* (Goodfellow, Bengio, Courville), chapters 4 and 8, free online |
| Retrieval for agents | This repository's [reference architecture](../00-reference-architecture/README.md) (semantic cache, RAG) and the [Inference Engineering module](../inference-engineering/README.md) (latency, TTFT and TPOT) |

## What is made up for teaching

Every dataset in [`labs/mlmath/data.py`](labs/mlmath/data.py) is small and invented so the numbers are the same on every laptop and the effects are easy to see:

- The **nine-dimension embedding** and its word table are a teaching device. Real embedding models learn their dimensions.
- The **knowledge base, tickets and labels** are fictional.
- The **prompt-injection rates** (0.5% attacks, 95% recall, 2% false positives) are example inputs, not measurements of any product.
- The **escalation history** and the **latency measurements** are invented. The latency line (about 12 ms per output token after about 0.4 s) is in a realistic range for a hosted model, but it does not describe any particular model or provider.

No API was called and no price is used in this module, so nothing here goes out of date with vendor changes. Library call names in the lessons were written for scikit-learn 1.x, numpy 2.x, scipy 1.x and PyTorch 2.x; check the current documentation before you rely on an exact signature.
