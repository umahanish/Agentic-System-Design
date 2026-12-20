# Lesson 7: Linear regression and mean squared error

> **Goal:** fit a straight line to data, score any line with mean squared error, and use the line to budget an agent's time and tokens.

![Linear regression](../assets/07-linear-regression.svg)

## The idea in one minute

Linear regression predicts a number from another number with a straight line: **ŷ = wx + b**. To choose the line, you need a score for "how wrong" a line is. The usual score is the **mean squared error (MSE)**: square each error and average them. The best line is the one with the smallest MSE. For one feature you can solve it exactly; lessons 8 and 9 show the general method that also trains neural networks.

## The formula, piece by piece

**ŷ = wx + b** and **J(w, b) = (1/n) Σᵢ (ŷᵢ − yᵢ)²**

| Symbol | Means | Lab 7 |
|---|---|---|
| x | Input | Output tokens in an answer |
| y | What really happened | Seconds the answer took to stream |
| ŷ | Prediction | Seconds the line predicts |
| w | Slope: change in ŷ per unit of x | Seconds per output token |
| b | Intercept: ŷ when x = 0 | Seconds before the first token |
| J | Loss: mean squared error | In seconds squared |

The exact best line (least squares): **w = Σ (x − x̄)(y − ȳ) / Σ (x − x̄)²** and **b = ȳ − w x̄**.

Squaring makes every error positive and punishes big misses most. √J, the root mean squared error, is back in the original unit.

## Worked example

Twelve answers, from 50 to 800 output tokens. Three guessed lines and the best one:

| Line | w (s per token) | b (s) | MSE J |
|---|---|---|---|
| Too flat | 0.008 | 1.0 | 2.397 |
| Too steep | 0.016 | 0.0 | 2.482 |
| Eyeballed | 0.012 | 0.4 | 0.273 |
| Least squares | 0.01207 | 0.438 | **0.268** |

The fitted line says **12.1 ms per output token** and **0.44 s** before the first token. A typical miss is √0.268 ≈ 0.52 s.

## Where it shows up in agentic systems

| Use | How |
|---|---|
| **Timeouts and max_tokens** | Invert the line: a 12 s tool timeout fits about (12 − 0.44) / 0.01207 ≈ **958** output tokens. Set max_tokens below that with a margin. |
| **Cost forecasting** | Cost per call against input and output tokens; spend per day against active users. |
| **Capacity planning** | Latency against load (until the knee, where the line stops being straight; see [Inference Engineering lesson 5](../../inference-engineering/lessons/05-metrics-and-slos.md)). |
| **Reading the serving engine** | The slope is the time per output token (TPOT) and the intercept is close to the time to first token (TTFT). |
| **Evaluation** | MSE and its square root score any numeric prediction, such as an agent's estimate of resolution time. |

## Pitfalls

- **Extrapolation.** The data stops at 800 tokens; the prediction for 1,000 tokens assumes the line keeps going.
- **Outliers pull hard**, because their errors are squared. Look at a plot before you trust a fit.
- **A straight line for a curved relationship.** Latency rises sharply near a server's capacity. Check the residuals for a pattern.
- **Correlation is not cause.** A fitted slope does not prove that changing x changes y.

## In numpy and scikit-learn

```python
import numpy as np
w, b = np.polyfit(tokens, seconds, deg=1)

from sklearn.linear_model import LinearRegression
model = LinearRegression().fit(tokens.reshape(-1, 1), seconds)
```

## In the lab

[Lab 7](../labs/README.md#lab-7-linear-regression) scores three guessed lines, solves the best one exactly, plots it and uses it to set max_tokens for a timeout. The exercise asks you to write `predict()`, `mse()` and `fit_line()`.

## Check yourself

1. Why square the errors instead of adding them up as they are?
2. The fitted intercept is 0.44 s. What does that number mean for a user?
3. A colleague fits the line on answers up to 800 tokens and uses it for 8,000. What do you say?

<details><summary>Answers</summary>

1. Positive and negative errors would cancel out, so a bad line could score 0. Squaring also makes the maths smooth, which lessons 8 and 9 need.
2. Roughly how long they wait before the first word appears (time to first token, plus overheads).
3. That is far outside the data. Measure some long answers first; at 8,000 tokens other effects (context length, server load) may bend the line.

</details>
