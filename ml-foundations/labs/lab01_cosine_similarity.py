"""Lab 1: cosine similarity, the score behind RAG retrieval and the semantic cache.

    python3 lab01_cosine_similarity.py
    python3 lab01_cosine_similarity.py --query "my parcel never came" --top 2
    python3 lab01_cosine_similarity.py --cache-threshold 0.5 --min-score 0
"""

from _cli import parser, table, title
from mlmath import vectors as vec
from mlmath.data import KB
from mlmath.embed import DIMENSIONS, describe, embed


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--query", default="I want my money back for a double charge")
    p.add_argument("--top", type=int, default=3)
    p.add_argument("--min-score", type=float, default=0.30)
    p.add_argument("--cache-threshold", type=float, default=0.90)
    a = p.parse_args(argv)

    title("Step 1: cosine measures direction, not length")
    pairs = [("a=(3,4)", [3, 4], "b=(4,3)", [4, 3]), ("a=(1,1)", [1, 1], "b=(10,10)", [10, 10]),
             ("a=(1,0)", [1, 0], "b=(0,2)", [0, 2]), ("a=(2,1)", [2, 1], "b=(-2,-1)", [-2, -1])]
    table([{"a": n1, "b": n2, "a.b": vec.dot(x, y), "|a||b|": vec.norm(x) * vec.norm(y),
            "cos": vec.cosine(x, y), "angle_deg": vec.angle_degrees(x, y), "euclidean": vec.euclidean(x, y)}
           for n1, x, n2, y in pairs], ["a", "b", "a.b", "|a||b|", "cos", "angle_deg", "euclidean"])
    print("Checkpoint: (1,1) and (10,10) score cos 1.0 although they are far apart. Same direction, same meaning.")

    title("Step 2: embed text into named dimensions")
    print("Dimensions: " + ", ".join(DIMENSIONS))
    q = embed(a.query)
    print(f"Query: {a.query!r}\n  -> {describe(q)}")

    title(f"Step 3: retrieve the top {a.top} knowledge-base articles (the R in RAG)")
    scored = sorted(((vec.cosine(q, embed(t + ' ' + body)), k, t) for k, (t, body) in KB.items()), reverse=True)
    table([{"rank": i + 1, "id": k, "article": t, "cosine": s} for i, (s, k, t) in enumerate(scored)],
          ["rank", "id", "article", "cosine"])
    kept = [k for s, k, _t in scored[:a.top] if s >= a.min_score]
    print(f"Top {a.top} with a floor of {a.min_score}: the agent puts {', '.join(kept) or 'nothing'} into its prompt.")
    print("Checkpoint: without the floor, rank 3 would add an unrelated article and cost tokens for nothing.")

    title(f"Step 4: a semantic cache answers again when cosine >= {a.cache_threshold}")
    cached = "How do I get a refund for a double charge?"
    rows = []
    for new in ["Can I get my money back, I was charged twice?", "Refund please, card charged twice",
                "How do I reset my password?", "My refund for the hotel booking"]:
        s = vec.cosine(embed(cached), embed(new))
        rows.append({"new_question": new, "cosine": s, "cache": "HIT" if s >= a.cache_threshold else "miss"})
    print(f"Cached question: {cached!r}")
    table(rows, ["new_question", "cosine", "cache"])
    print("Checkpoint: a threshold too low serves the hotel question the card-refund answer. Tune it on real pairs.")


if __name__ == "__main__":
    main()
