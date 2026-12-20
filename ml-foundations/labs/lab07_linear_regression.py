"""Lab 7: linear regression, predict how long an answer takes to stream from its length.

    python3 lab07_linear_regression.py
    python3 lab07_linear_regression.py --tokens 1500 --timeout 15
"""

from _cli import parser, plot, table, title
from mlmath import regression as reg
from mlmath.data import LATENCY


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--tokens", type=float, default=1000, help="output tokens of the answer to predict")
    p.add_argument("--timeout", type=float, default=12.0, help="the tool-call timeout in seconds")
    a = p.parse_args(argv)
    xs = [x for x, _ in LATENCY]
    ys = [y for _, y in LATENCY]

    title("Step 1: score three guessed lines with the mean squared error")
    rows = []
    for name, w, b in (("too flat", 0.008, 1.0), ("too steep", 0.016, 0.0), ("eyeballed", 0.012, 0.4)):
        rows.append({"line": name, "w (s per token)": w, "b (s)": b, "MSE J": reg.mse(xs, ys, w, b)})
    table(rows, ["line", "w (s per token)", "b (s)", "MSE J"])
    print("J = (1/n) sum (y_hat - y)^2. Squaring makes every miss count and big misses count most.")

    title("Step 2: the best line, solved exactly")
    w, b = reg.fit_least_squares(xs, ys)
    j = reg.mse(xs, ys, w, b)
    print(f"y_hat = {w:.5f} x + {b:.3f}  ->  {w * 1000:.1f} ms per output token, {b:.2f} s before the first token.")
    print(f"MSE J = {j:.4f} s^2, so a typical miss is about sqrt(J) = {j ** 0.5:.2f} s.")
    table([{"tokens": x, "actual_s": y, "predicted_s": reg.predict(x, w, b), "error_s": reg.predict(x, w, b) - y}
           for x, y in LATENCY[::2]], ["tokens", "actual_s", "predicted_s", "error_s"])
    plot({"fitted line": [(x, reg.predict(x, w, b)) for x in range(50, 801, 25)], "measured": list(zip(xs, ys))},
         marks=".o")

    title("Step 3: use it in the agent")
    t = reg.predict(a.tokens, w, b)
    max_tokens = (a.timeout - b) / w
    print(f"An answer of {a.tokens:g} tokens should take about {t:.1f} s (outside the data: extrapolation, take care).")
    print(f"To finish inside a {a.timeout:g} s timeout, cap max_tokens at about {max_tokens:.0f}, minus a safety margin.")
    print("Checkpoint: the slope is the time per output token (TPOT) and the intercept is close to TTFT.")
    print("See the Inference Engineering module, lesson 1, for why the line is straight.")


if __name__ == "__main__":
    main()
