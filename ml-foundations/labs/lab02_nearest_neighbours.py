"""Lab 2: k-nearest neighbours, a router that needs no training: label a ticket by its closest examples.

    python3 lab02_nearest_neighbours.py
    python3 lab02_nearest_neighbours.py --ticket "my delivery was charged twice" --k 5
    python3 lab02_nearest_neighbours.py --distance euclidean
"""

from _cli import parser, table, title
from mlmath import knn, vectors as vec
from mlmath.data import TICKETS
from mlmath.embed import describe, embed

POINTS_2D = {"billing": [(1.0, 4.2), (1.6, 3.6), (2.2, 4.6), (1.2, 3.0), (2.6, 3.8)],
             "access": [(4.4, 1.2), (5.2, 1.8), (4.8, 0.6), (5.8, 1.0), (4.0, 2.0)]}
QUERY_2D = (3.4, 2.6)


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--ticket", default="I was charged twice and want a refund for the delivery")
    p.add_argument("--k", type=int, default=3)
    p.add_argument("--distance", choices=["cosine", "euclidean"], default="cosine")
    a = p.parse_args(argv)
    dist = knn.cosine_distance if a.distance == "cosine" else vec.euclidean

    title("Step 1: Euclidean distance on a flat map, k = 3")
    pts = [p_ for lab in POINTS_2D.values() for p_ in lab]
    labels = [lab for lab, ps in POINTS_2D.items() for _ in ps]
    guess, near = knn.predict(QUERY_2D, pts, labels, k=3)
    table([{"neighbour": f"({pts[i][0]}, {pts[i][1]})", "label": labels[i], "distance": d} for i, d in near],
          ["neighbour", "label", "distance"])
    print(f"Query {QUERY_2D}: the 3 nearest vote {guess!r}. d(x, q) = sqrt(sum (x_j - q_j)^2).")

    title(f"Step 2: route a new ticket by its {a.k} nearest labelled tickets ({a.distance} distance)")
    vecs = [embed(t) for t, _ in TICKETS]
    labs = [lab for _, lab in TICKETS]
    q = embed(a.ticket)
    guess, near = knn.predict(q, vecs, labs, k=a.k, distance=dist)
    print(f"Ticket: {a.ticket!r} -> {describe(q)}")
    table([{"rank": r + 1, "example": TICKETS[i][0], "intent": labs[i], "distance": d} for r, (i, d) in enumerate(near)],
          ["rank", "example", "intent", "distance"])
    print(f"Vote: {guess!r}. Add an example and the router changes: no retraining, just more rows.")

    title("Step 3: how good is it? Leave-one-out accuracy for each k")
    rows = []
    for k in (1, 3, 5, 7):
        rows.append({"k": k, "cosine": knn.leave_one_out_accuracy(vecs, labs, k, knn.cosine_distance),
                     "euclidean": knn.leave_one_out_accuracy(vecs, labs, k, vec.euclidean)})
    table(rows, ["k", "cosine", "euclidean"])
    misses = []
    for i, v in enumerate(vecs):
        rest = [x for j, x in enumerate(vecs) if j != i]
        rest_labels = [x for j, x in enumerate(labs) if j != i]
        g, _ = knn.predict(v, rest, rest_labels, a.k, dist)
        if g != labs[i]:
            misses.append(f"{TICKETS[i][0]!r} (labelled {labs[i]}, voted {g})")
    print(f"Misses with k = {a.k} and {a.distance}: " + ("; ".join(misses) or "none"))
    print("Checkpoint: the misses are two-topic tickets. Better examples help more than a cleverer k.")

    title("Step 4: one short ticket, two distances")
    long_t = "Still late"
    for name, d in (("cosine", knn.cosine_distance), ("euclidean", vec.euclidean)):
        g, n = knn.predict(embed(long_t), vecs, labs, k=3, distance=d)
        print(f"{name:9} -> {g:8} neighbours: " + "; ".join(repr(TICKETS[i][0]) for i, _d in n))
    print(f"{long_t!r} is a short vector. Euclidean finds other short vectors, whatever their topic.")
    print("Text embeddings are compared by direction, so vector databases default to cosine or dot product.")


if __name__ == "__main__":
    main()
