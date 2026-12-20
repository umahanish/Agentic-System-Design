"""Lab 3: PCA, squeeze many dimensions into a few and see how much you keep.

    python3 lab03_pca.py
    python3 lab03_pca.py --components 3
"""

from _cli import parser, plot, table, title
from mlmath import pca
from mlmath.data import TICKET_SIZE, TICKETS
from mlmath.embed import DIMENSIONS, embed


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--components", type=int, default=2)
    a = p.parse_args(argv)

    title("Step 1: two measurements that move together")
    pts = [list(x) for x in TICKET_SIZE]
    (v,), (lam,), mu, total = pca.components(pts, 1)
    print(f"Mean (words, minutes) = ({mu[0]:.1f}, {mu[1]:.1f})")
    print(f"PC1 direction v = ({v[0]:.3f}, {v[1]:.3f}), |v| = 1")
    print(f"Variance along PC1 {lam:.1f} of {total:.1f} total: {lam / total:.1%} retained with one number per ticket.")
    rows = [{"words": x[0], "minutes": x[1], "z = v.(x - mu)": pca.project(x, mu, v)} for x in pts[::3]]
    table(rows, ["words", "minutes", "z = v.(x - mu)"])
    print("Checkpoint: z is the position along the line. Two numbers became one, and you lost very little.")

    title(f"Step 2: nine-dimensional ticket embeddings down to {a.components} components")
    vecs = [embed(t) for t, _ in TICKETS]
    comps, values, mu, total = pca.components(vecs, len(DIMENSIONS))
    shares = [sum(values[:i]) / total for i in range(1, len(values) + 1)]
    rows = []
    kept = 0.0
    for i, (c, val) in enumerate(zip(comps[:max(a.components, 2)], values), 1):
        kept += val
        top = sorted(zip(DIMENSIONS, c), key=lambda d: -abs(d[1]))[:2]
        rows.append({"component": f"PC{i}", "variance": val, "share": val / total, "cumulative": kept / total,
                     "leans_on": ", ".join(f"{n} {w:+.2f}" for n, w in top)})
    table(rows, ["component", "variance", "share", "cumulative", "leans_on"])
    need = next(i for i, share in enumerate(shares, 1) if share >= 0.9 - 1e-9)
    print(f"To keep 90% of the variance you need {need} of the {len(DIMENSIONS)} components (try --components {need}).")

    title("Step 3: plot every ticket on PC1 and PC2")
    groups: dict[str, list[tuple[float, float]]] = {}
    for (_t, lab), x in zip(TICKETS, vecs):
        groups.setdefault(lab, []).append((pca.project(x, mu, comps[0]), pca.project(x, mu, comps[1])))
    plot(groups)
    print("Checkpoint: intents form clusters. This is how you eyeball an embedding space, spot a new cluster")
    print("of questions your agent has no article for, or see this week's queries drift away from last month's.")


if __name__ == "__main__":
    main()
