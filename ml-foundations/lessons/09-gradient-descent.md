# Lesson 9: Gradient descent

> **Goal:** train parameters by walking downhill on the loss, and choose a learning rate that converges.

![Gradient descent](../assets/09-gradient-descent.svg)

## The idea in one minute

Start with any parameters. Compute the gradient (lesson 8), which points uphill. Take a small step the other way. Repeat until the loss stops falling. That is **gradient descent**, and it is how linear and logistic regression, neural networks and every large language model are trained.

The size of the step is the **learning rate**, η (eta). Too small and training crawls; too large and each step overshoots the bottom, climbs the other side and diverges.

## The formula, piece by piece

**θ ← θ − η ∇J(θ)**, with θ = (w, b)

| Symbol | Means |
|---|---|
| θ | All the parameters together |
| ∇J(θ) | The gradient: (∂J/∂w, ∂J/∂b) |
| η | Learning rate: how far to step |
| ← | "Becomes": update and repeat |

One step written out: w ← w − η ∂J/∂w and b ← b − η ∂J/∂b, both using the gradient at the *old* point.

## Worked example

Lab 9 fits the latency line (x in thousands of tokens) from w = 0, b = 0 with η = 0.5:

| Step | w | b | J |
|---|---|---|---|
| 0 | 0.000 | 0.000 | 37.224 |
| 1 | 2.866 | 5.388 | 6.261 |
| 10 | 5.826 | 3.123 | 2.407 |
| 50 | 11.134 | 0.841 | 0.316 |
| 200 | 12.072 | 0.438 | 0.268 |

After 200 steps it matches the exact answer from lesson 7 (w = 12.073, b = 0.438).

| η | Loss after 100 steps | Verdict |
|---|---|---|
| 0.01 | 5.120 | Still going |
| 0.1 | 1.127 | Still going |
| 0.5 | 0.268 | At the bottom |
| 0.9 | grows without limit | Diverges |

The first step jumps b up to 5.4 because the loss is steepest along b. The largest safe learning rate is set by the steepest direction.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **LLM pre-training and fine-tuning** | The loss is cross-entropy (lesson 6) on batches of text; the update is a refined gradient descent (Adam or AdamW) with a learning-rate schedule. |
| **Your own small models** | Routers, guardrail classifiers, escalation models and rerankers that you train on your labelled tickets use the same loop. |
| **Stochastic gradient descent** | Real training computes the gradient on a small random batch, not all the data, so each step is cheap and noisy. |
| **Reading training dashboards** | A falling, flattening loss is healthy; a loss that rises or turns into NaN usually means the learning rate is too high. |
| **Hyperparameter choices** | Learning rate, batch size and number of steps are what you set when you fine-tune a model through a provider's API. |

## Pitfalls

- **Learning rate too high**: the loss rises or oscillates. Halve it.
- **Learning rate too low**: the loss falls but slowly. Raise it, or use a schedule (warm up, then decay).
- **Unscaled features**: a long, narrow valley (the ellipses in the picture) forces a small step for everyone. Scaling x into a similar range helps.
- **Stopping too early or too late**: watch a held-out loss and stop when it stops improving (early stopping), to avoid overfitting.

## In numpy and PyTorch

```python
for _ in range(steps):                       # numpy, by hand
    err = w * x + b - y
    w -= lr * 2 * (x * err).mean()
    b -= lr * 2 * err.mean()

opt = torch.optim.SGD([w, b], lr=0.5)        # PyTorch does the same loop
for _ in range(steps):
    opt.zero_grad(); loss_fn().backward(); opt.step()
```

## In the lab

[Lab 9](../labs/README.md#lab-9-gradient-descent) runs gradient descent on the latency data, plots the loss curve and compares five learning rates. The exercise asks you to write `step()`, `descend()` and `diverged()`.

## Check yourself

1. The loss goes 37, 6, 40, 300. What do you change?
2. Why does each step use the gradient at the old point for both w and b?
3. How is training an LLM like lab 9, and how is it different?

<details><summary>Answers</summary>

1. Lower the learning rate: the steps overshoot and the loss climbs.
2. The gradient describes the slope at one point. Updating w first and then using the new w for b's slope would mix two points and change the method.
3. Same loop: loss, gradient, step. Different: billions of parameters, a cross-entropy loss on text, small random batches, the Adam optimiser and a learning-rate schedule, on many GPUs.

</details>
