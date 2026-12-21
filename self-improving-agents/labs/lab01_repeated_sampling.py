"""Lab 1: repeated sampling, how often at least one of k attempts is right, and what k attempts cost.

    python3 lab01_repeated_sampling.py
    python3 lab01_repeated_sampling.py --target 0.99 --tokens 4000
"""

from _cli import bar, parser, table, title
from sia import sampling
from sia.data import TASKS

KS = [1, 2, 4, 8, 16, 32, 64]


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--target", type=float, default=0.9, help="coverage you want for each task")
    p.add_argument("--tokens", type=int, default=2000, help="tokens one attempt uses")
    p.add_argument("--price", type=float, default=15.0, help="dollars per million tokens (illustrative)")
    a = p.parse_args(argv)

    title("Step 1: coverage = 1 - (1 - p)^k, for one attempt right 25% of the time")
    for k in KS:
        c = sampling.coverage(0.25, k)
        print(f"  k = {k:>2}  coverage {c:6.1%}  {bar(c, 1.0, 40)}")
    print("Checkpoint: each attempt removes the same share (p) of the chance that is left: fast at first, then slow.")

    title("Step 2: the formula against 400 simulated runs of each task")
    rows = []
    for t in TASKS:
        rows.append({"task": t["id"], "level": t["level"], "p": t["p"],
                     "k=1": sampling.empirical_coverage(t, 1), "k=8": sampling.empirical_coverage(t, 8),
                     "k=32": sampling.empirical_coverage(t, 32), "formula k=32": sampling.coverage(t["p"], 32)})
    table(rows, ["task", "level", "p", "k=1", "k=8", "k=32", "formula k=32"])
    print("Checkpoint: why is the simulation close to the formula but not equal to it?")

    title(f"Step 3: attempts needed for {a.target:.0%} coverage, and their cost")
    one = a.tokens * a.price / 1_000_000
    rows = []
    for t in TASKS:
        k = sampling.samples_needed(t["p"], a.target)
        rows.append({"task": t["id"], "title": t["title"], "p": t["p"], "attempts": k, "dollars": k * one})
    table(rows, ["task", "title", "p", "attempts", "dollars"])
    print(f"One attempt of {a.tokens:,} tokens at ${a.price:g} per million tokens costs ${one:.3f} (illustrative).")
    print("Checkpoint: the hardest task needs many times the attempts of the easiest. Is it worth it?")
    print("Coverage is not the answer you ship: lab 2 shows how hard it is to pick the right attempt.")


if __name__ == "__main__":
    main()
