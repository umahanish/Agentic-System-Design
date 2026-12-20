"""Lab 9: gradient descent, learn w and b by walking downhill, and pick a learning rate that works.

    python3 lab09_gradient_descent.py
    python3 lab09_gradient_descent.py --lr 0.9 --steps 30
"""

from _cli import bar, parser, plot, table, title
from mlmath import regression as reg
from mlmath.data import LATENCY

XS = [x / 1000 for x, _ in LATENCY]
YS = [y for _, y in LATENCY]


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--lr", type=float, default=0.5, help="learning rate eta")
    p.add_argument("--steps", type=int, default=200)
    a = p.parse_args(argv)
    best_w, best_b = reg.fit_least_squares(XS, YS)

    title(f"Step 1: theta <- theta - eta grad J(theta), eta = {a.lr}, from w = 0, b = 0")
    path = reg.gradient_descent(XS, YS, a.lr, a.steps)
    shown = [0, 1, 2, 3, 4, 5, 10, 25, 50, 100, a.steps]
    table([{"step": s, "w": path[s][0], "b": path[s][1], "J": path[s][2]} for s in shown if s < len(path)],
          ["step", "w", "b", "J"])
    w, b, j = path[-1]
    print(f"After {a.steps} steps: w = {w:.3f}, b = {b:.3f}. Exact answer (lab 7): w = {best_w:.3f}, b = {best_b:.3f}.")

    title("Step 2: the loss curve")
    plot({"J by step": [(s, path[s][2]) for s in range(min(40, len(path)))]}, height=10)

    title("Step 3: the learning rate decides everything")
    rows = []
    best_j = reg.mse(XS, YS, best_w, best_b)
    for lr in (0.01, 0.1, 0.5, 0.8, 0.9):
        pth = reg.gradient_descent(XS, YS, lr, 100)
        final = pth[-1][2]
        if final > pth[0][2]:
            verdict = "diverges"
        elif final <= best_j * 1.01:
            verdict = "at the bottom"
        else:
            verdict = "still going"
        rows.append({"eta": lr, "J after 100": final if final < 1e6 else float("inf"),
                     "above_best": f"{final - best_j:.5f}" if final < 1e6 else "-", "verdict": verdict,
                     "": bar(min(final, pth[0][2]), pth[0][2], 24)})
    table(rows, ["eta", "J after 100", "above_best", "verdict", ""])
    print("Too small crawls; too large overshoots the bottom of the bowl and climbs out.")
    print("Checkpoint: why does b need a smaller step than w here? (Hint: dJ/db changes faster; look at lab 8.)")

    title("Step 4: the same idea trains LLMs")
    print("A model with billions of weights does the same thing: compute the loss (cross-entropy, lab 6) on a")
    print("batch of text, take the partial derivative for every weight (lab 8), step downhill, repeat.")
    print("Fine-tuning a small classifier for your agent's router is this loop on your own labelled tickets.")


if __name__ == "__main__":
    main()
