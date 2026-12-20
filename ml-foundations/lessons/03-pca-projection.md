# Lesson 3: PCA projection

> **Goal:** squeeze many dimensions into a few, say how much you kept, and use it to see an embedding space.

![PCA projection](../assets/03-pca-projection.svg)

## The idea in one minute

**Principal component analysis (PCA)** finds the direction in which your data spreads the most. That direction is the **first principal component (PC1)**. The second (PC2) is the direction of most remaining spread at right angles to the first, and so on.

You then describe each point by where it lands along those few directions. If the data mostly lies along a line, one number per point keeps almost everything. The share you keep is the **variance retained**.

## The formula, piece by piece

**z = vᵀ (x − μ), with ‖v‖ = 1**

| Symbol | Means |
|---|---|
| x | One data point (for example, one embedding) |
| μ | The mean of all points: subtract it so the cloud is centred on zero |
| v | A principal component: a unit-length direction (‖v‖ = 1) |
| z | The point's coordinate along v: a dot product |

The components are the eigenvectors of the data's **covariance matrix**, and each eigenvalue is the variance along its component. **Variance retained** for the first *k* components is the sum of their eigenvalues divided by the total. The lab finds them with **power iteration**: multiply a vector by the covariance matrix, normalise, repeat.

## Worked example

Twelve tickets measured two ways: words in the ticket and minutes to resolve it. The mean is (43.8 words, 20.6 minutes) and PC1 is v = (0.915, 0.404).

The ticket with 12 words and 9 minutes lands at z = 0.915 × (12 − 43.8) + 0.404 × (9 − 20.6) ≈ **−33.8**.

PC1 holds 507.1 of the 523.0 total variance: **97.0% retained** with one number per ticket instead of two.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **See the embedding space** | Project ticket or document embeddings onto PC1 and PC2 and plot them. Clusters are topics; an empty area between clusters is a gap in your knowledge base. |
| **Find drift** | Project this week's questions with last month's components. A cloud that moved means users ask about new things, so retrieval and routing need new content. |
| **Spot outliers** | Points far from every cluster are unusual requests: good candidates for review or for new eval cases. |
| **Make vectors smaller** | Keep the components that hold most of the variance to cut storage and search cost, then check that retrieval quality holds. |
| **Explain a feature space** | The component's largest weights say what it "leans on" (lab 3 prints them). |

## Pitfalls

- **Scale first** when features use different units, or the one with the biggest numbers becomes PC1.
- **High variance is not the same as useful.** PCA does not know your labels. The direction that separates two intents can carry little variance.
- **Two components rarely keep most of a real embedding.** Lab 3 needs 4 of 9 components for 90%; a real 1,024-dimension embedding needs many more. A 2-D plot is a map, not the territory.
- **For pictures, UMAP or t-SNE** often separate clusters better, but their distances are harder to read. PCA is linear, fast and repeatable.

## In numpy and scikit-learn

```python
from sklearn.decomposition import PCA
pca = PCA(n_components=2).fit(embeddings)
xy = pca.transform(embeddings)                 # z for every point, on PC1 and PC2
pca.explained_variance_ratio_.cumsum()          # variance retained
```

## In the lab

[Lab 3](../labs/README.md#lab-3-pca) finds PC1 for the two measurements, then reduces 24 nine-dimensional ticket embeddings to two components and plots them by intent in the terminal. The exercise asks you to write `center()`, `project()` and `components_needed()`.

## Check yourself

1. What does "variance retained 97%" mean in plain words?
2. Why must you subtract the mean before you project?
3. You plot this month's and last month's questions on the same PC1 and PC2. What would a new cluster tell you?

<details><summary>Answers</summary>

1. Describing each point by one number (its position along PC1) keeps 97% of how much the points differ from each other; 3% of the spread is lost.
2. The components are directions through the centre of the cloud. Without centring, the first direction mostly points at the mean, not along the spread.
3. Users now ask about a topic they did not ask about before. Check whether the knowledge base, the router's examples and the evals cover it.

</details>
