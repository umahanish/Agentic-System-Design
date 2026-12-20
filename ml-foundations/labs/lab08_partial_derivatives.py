"""Lab 8: partial derivatives, which way is downhill for each parameter, and by how much.

    python3 lab08_partial_derivatives.py
    python3 lab08_partial_derivatives.py --w 15 --b 0
"""

from _cli import bar, parser, table, title
from mlmath import regression as reg
from mlmath.data import LATENCY

XS = [x / 1000 for x, _ in LATENCY]  # thousands of output tokens, so w is seconds per 1,000 tokens
YS = [y for _, y in LATENCY]


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--w", type=float, default=6.0, help="seconds per 1,000 tokens")
    p.add_argument("--b", type=float, default=2.0, help="seconds before the first token")
    a = p.parse_args(argv)

    title(f"Step 1: slice the loss along w with b fixed at {a.b}")
    rows = []
    for w in (0, 3, 6, 9, 12, 15, 18):
        j = reg.mse(XS, YS, w, a.b)
        rows.append({"w": w, "J(w, b)": j, "": bar(j, reg.mse(XS, YS, 0, a.b), 30)})
    table(rows, ["w", "J(w, b)", ""])
    print("A bowl. The partial derivative dJ/dw is the slope of this slice at one point.")

    title(f"Step 2: the slopes at w = {a.w}, b = {a.b}, by formula and by a numerical check")
    gw, gb = reg.gradients(XS, YS, a.w, a.b)
    nw = reg.numeric_derivative(lambda w: reg.mse(XS, YS, w, a.b), a.w)
    nb = reg.numeric_derivative(lambda b: reg.mse(XS, YS, a.w, b), a.b)
    table([{"partial": "dJ/dw = (2/n) sum x_i (y_hat_i - y_i)", "formula": gw, "numeric": nw},
           {"partial": "dJ/db = (2/n) sum (y_hat_i - y_i)", "formula": gb, "numeric": nb}],
          ["partial", "formula", "numeric"])
    print("The numeric column nudges one parameter by +-0.00001 and holds the other still. That is all 'partial' means.")

    title("Step 3: read the signs")
    for name, g in (("w", gw), ("b", gb)):
        move = "increase" if g < 0 else "decrease"
        print(f"dJ/d{name} = {g:+.3f}: J goes {'down' if g < 0 else 'up'} as {name} grows, so {move} {name}.")
    print("Checkpoint: the gradient (dJ/dw, dJ/db) points uphill. Gradient descent (lab 9) steps the other way.")
    print("Frameworks such as PyTorch compute these partials for billions of weights automatically (autograd).")


if __name__ == "__main__":
    main()
