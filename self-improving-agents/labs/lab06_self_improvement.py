"""Lab 6: self-improvement loops, keeping only checked work and evolving a prompt against an evaluator.

    python3 lab06_self_improvement.py
    python3 lab06_self_improvement.py --generations 20 --seed 2
"""

from _cli import parser, table, title
from sia import evolve
from sia.data import GENOME_START, VERIFIERS


def show(g):
    return f"steps={g['steps']} cite_kb={g['cite_kb']} polite={g['polite']} words={g['words']}"


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--p-right", type=float, default=0.3, help="share of generated examples that are right")
    p.add_argument("--generations", type=int, default=12)
    p.add_argument("--seed", type=int, default=5)
    a = p.parse_args(argv)

    title(f"Step 1: STaR-style filtering. Generate 400 worked examples ({a.p_right:.0%} right), keep those that pass")
    rows = []
    for name, v in VERIFIERS.items():
        r = evolve.star_round(a.p_right, v)
        rows.append({"check": name, "kept": r["kept"], "purity": r["purity"]})
    table(rows, ["check", "kept", "purity"])
    print("Kept examples become few-shot examples or fine-tuning data for the next round.")
    print("Checkpoint: with the type check, how many wrong examples would the agent learn from?")

    title("Step 2: evolve a ticket-summary prompt against a lazy automatic judge")
    hist = evolve.evolve(GENOME_START, evolve.lazy_judge, generations=a.generations, seed=a.seed)
    rows = [{"gen": i + 1, "best by the judge": show(g), "judge score": evolve.lazy_judge(g),
             "human score": evolve.true_quality(g)} for i, g in enumerate(hist)]
    table(rows, ["gen", "best by the judge", "judge score", "human score"])
    print("Checkpoint: the judge score only goes up. What happens to the human score, and why?")

    title("Step 3: the same loop against the careful (human-graded) evaluator")
    best = evolve.evolve(GENOME_START, evolve.true_quality, generations=a.generations, seed=a.seed)[-1]
    lazy = hist[-1]
    print(f"  careful evaluator: {show(best)}   human score {evolve.true_quality(best):.2f}")
    print(f"  lazy judge:        {show(lazy)}   human score {evolve.true_quality(lazy):.2f}")
    print("The loop optimises whatever the evaluator rewards. That is Goodhart's law, also called reward hacking.")
    print("Design: hold out a human-graded set the loop never sees, and stop when its score stops rising.")


if __name__ == "__main__":
    main()
