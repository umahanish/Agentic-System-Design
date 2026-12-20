# Glossary

| Term | Meaning |
|---|---|
| **Abstain** | Decline to decide and hand the case to a person or a larger model, usually because uncertainty is high |
| **Autograd** | A framework feature that computes the gradient of a loss automatically (PyTorch, JAX) |
| **Backpropagation** | The chain rule applied layer by layer to compute every weight's partial derivative |
| **Base rate (prior)** | How common something is before you look at any evidence |
| **Bit** | The unit of entropy with log base 2: one fair yes-or-no question |
| **Calibration** | Whether predicted probabilities match how often things really happen |
| **Centring** | Subtracting the mean from every point, before PCA |
| **Cosine distance** | 1 − cosine similarity |
| **Cosine similarity** | The cosine of the angle between two vectors |
| **Covariance matrix** | A table of how each pair of features varies together; PCA's components are its eigenvectors |
| **Cross-entropy** | −log of the probability a model gave the right answer, averaged; the usual training loss |
| **Decision boundary** | Where a classifier switches label; for logistic regression, where z = 0 |
| **Dot product** | Sum of the products of matching elements of two vectors |
| **Drift** | A change over time in the inputs a system sees |
| **Eigenvalue** | The variance along a principal component |
| **Embedding** | A vector that represents the meaning of text (or an image) |
| **Entropy** | Uncertainty of a probability distribution, in bits |
| **Euclidean distance** | Straight-line distance between two points |
| **Evidence** | P(B): how likely the observation is overall |
| **False positive rate** | Share of negatives wrongly flagged |
| **Gradient** | The vector of all partial derivatives of the loss; it points uphill |
| **Gradient descent** | Repeatedly stepping against the gradient to reduce the loss |
| **k-nearest neighbours (k-NN)** | Labelling a point by a vote of its k closest labelled examples |
| **Learning rate (η)** | The size of each gradient descent step |
| **Least squares** | The line that minimises the sum of squared errors, solved exactly |
| **Likelihood** | P(B \| A): how likely the evidence is if A is true |
| **Log loss** | Cross-entropy for a yes-or-no classifier |
| **Logistic regression** | A linear score passed through the sigmoid to give a probability |
| **Loss (J)** | A number that says how wrong a model is; training makes it small |
| **Mean squared error (MSE)** | The average of squared prediction errors |
| **Norm** | The length of a vector |
| **Partial derivative** | The rate of change of a function along one variable, holding the others still |
| **Perplexity** | 2 to the power of the average cross-entropy in bits |
| **Posterior** | P(A \| B): the belief after seeing the evidence |
| **Power iteration** | Repeatedly multiplying a vector by a matrix and normalising, to find its top eigenvector |
| **Precision** | Of the items flagged, the share that were truly positive |
| **Principal component** | A direction of greatest remaining spread in the data |
| **Recall** | Of the truly positive items, the share that were flagged |
| **Semantic cache** | A cache that reuses an answer when a new question is similar enough to a cached one |
| **Sigmoid** | 1 / (1 + e⁻ᶻ): squashes any number into the range 0 to 1 |
| **Softmax** | Turns a list of scores into probabilities that add up to 1 |
| **Temperature** | Divides scores before softmax: low is sharp, high is flat |
| **Threshold** | The probability or score at which a decision changes |
| **Variance retained** | The share of total variance kept by the chosen principal components |
| **Vector** | An ordered list of numbers |
