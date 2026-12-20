# Lesson 8: Partial derivatives

> **Goal:** find which way is downhill for each parameter of a loss, by formula and by a numerical check.

![Partial derivative](../assets/08-partial-derivative.svg)

## The idea in one minute

A model has several parameters, such as w and b. The loss J(w, b) depends on all of them. A **partial derivative** asks a simple question about one of them: *if I nudge only this parameter, holding the others still, how fast does the loss change?*

- A **negative** partial derivative means the loss goes down as the parameter grows: increase it.
- A **positive** one means decrease it.
- **Zero** means you are at the bottom along that direction.

All the partial derivatives together form the **gradient**, ∇J = (∂J/∂w, ∂J/∂b). It points uphill. Lesson 9 walks the other way.

## The formula, piece by piece

For the MSE loss of lesson 7, J = (1/n) Σ (wxᵢ + b − yᵢ)²:

**∂J/∂w = (2/n) Σ xᵢ (ŷᵢ − yᵢ)** and **∂J/∂b = (2/n) Σ (ŷᵢ − yᵢ)**

How to get there: the derivative of (something)² is 2 × (something) × (the derivative of the something). The something is ŷᵢ − yᵢ = wxᵢ + b − yᵢ. Its derivative with respect to w is xᵢ, and with respect to b is 1.

**Check any derivative numerically** with a central difference: **(f(x + h) − f(x − h)) / 2h**, with a small h such as 0.00001. If the formula and the nudge test agree, the formula is right.

## Worked example

Lab 8 uses the latency data with x in thousands of tokens, at w = 6 and b = 2:

| Partial | Formula | Nudge test |
|---|---|---|
| ∂J/∂w | −1.421 | −1.421 |
| ∂J/∂b | −1.855 | −1.855 |

Both are negative: increase w and increase b. The slice of the loss along w (with b fixed at 2) is a bowl with its bottom near w = 9.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Training every model you call** | Backpropagation is the chain rule applied to compute ∂J/∂(weight) for billions of weights. Frameworks such as PyTorch and JAX do it automatically (autograd). |
| **Fine-tuning and adapters** | LoRA and other parameter-efficient methods compute partials only for a small set of new weights. |
| **Sensitivity of a design** | ∂cost/∂(output tokens) and ∂latency/∂(context length) tell you which lever moves the result most. The same idea, applied to a cost model. |
| **Prompt and context optimisation** | Tools that tune soft prompts or embeddings use gradients; text-only prompt tuning borrows the vocabulary ("textual gradients") but not the maths. |
| **Debugging training** | Gradients that are all zero, or huge, explain a model that stopped learning or blew up. |

## Pitfalls

- **Forgetting the inner derivative.** ∂J/∂w has an xᵢ inside the sum; ∂J/∂b does not.
- **A step h that is too large or too small.** Too large is inaccurate; too small loses precision to rounding. 1e-5 is a good start.
- **Reading the sign backwards.** The gradient points uphill. To lower the loss, move against it.

## In Python and PyTorch

```python
import torch
w = torch.tensor(6.0, requires_grad=True); b = torch.tensor(2.0, requires_grad=True)
loss = ((w * x + b - y) ** 2).mean()
loss.backward()
w.grad, b.grad          # the partial derivatives, computed for you
```

## In the lab

[Lab 8](../labs/README.md#lab-8-partial-derivatives) slices the loss along w, computes both partial derivatives by formula and by the nudge test, and reads their signs. The exercise asks you to write `dj_dw()`, `dj_db()` and `numeric_derivative()`.

## Check yourself

1. ∂J/∂b = +0.8 at the current point. Which way do you move b?
2. Why does ∂J/∂w have an xᵢ in it?
3. Your hand-written gradient gives 3.1 and the nudge test gives −3.1. What is the likely bug?

<details><summary>Answers</summary>

1. Decrease b: the loss rises as b grows.
2. Changing w changes each prediction by xᵢ (because ŷᵢ = wxᵢ + b), so each error's effect on the loss is scaled by xᵢ.
3. A sign error, usually (y − ŷ) instead of (ŷ − y).

</details>
