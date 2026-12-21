"""Lab 3: weak verifiers, combining noisy checks in log-odds, and checking each step, not just the end.

    python3 lab03_weak_verifiers.py
    python3 lab03_weak_verifiers.py --prior 0.1 --step-threshold 0.6
"""

from _cli import bar, parser, table, title
from sia import verify
from sia.data import STEPS, VERIFIERS


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--prior", type=float, default=0.3, help="share of candidate answers that are right")
    p.add_argument("--step-threshold", type=float, default=0.5, help="step score below which a step is flagged")
    a = p.parse_args(argv)

    title("Step 1: what one result of each check is worth, in log-odds")
    rows = [{"check": n, "tpr": v["tpr"], "fpr": v["fpr"], "pass adds": verify.weight(v["tpr"], v["fpr"], True),
             "fail adds": verify.weight(v["tpr"], v["fpr"], False)} for n, v in VERIFIERS.items()]
    table(rows, ["check", "tpr", "fpr", "pass adds", "fail adds"])
    print("Checkpoint: the type check passes 98% of right answers. Why is its pass worth so little?")

    title(f"Step 2: one candidate, four checks, prior {a.prior:.0%}")
    results = {"unit tests": True, "type check": True, "LLM judge": False, "reward model": True}
    z = verify.log_odds(a.prior)
    print(f"  start                      log-odds {z:+.2f}   P(right) {verify.prob(z):6.1%}")
    for name, ok in results.items():
        v = VERIFIERS[name]
        z += verify.weight(v["tpr"], v["fpr"], ok)
        print(f"  {name:12} {'pass' if ok else 'FAIL':>4}         log-odds {z:+.2f}   P(right) {verify.prob(z):6.1%}  {bar(verify.prob(z), 1, 30)}")
    print("Checkpoint: the LLM judge failed it. Why is it still likely right?")

    title("Step 3: 2,000 simulated candidates, four ways to decide")
    sims = verify.simulate(VERIFIERS, a.prior)
    rules = {
        "unit tests only": lambda r: r["unit tests"],
        "all four must pass": lambda r: all(r.values()),
        "most checks pass (3 of 4)": lambda r: sum(r.values()) >= 3,
        "log-odds > 0 (weighted)": lambda r: verify.combine(
            a.prior, [(VERIFIERS[n]["tpr"], VERIFIERS[n]["fpr"], ok) for n, ok in r.items()]) > 0.5,
    }
    rows = []
    for name, rule in rules.items():
        prec, rec = verify.precision_recall([(right, rule(r)) for right, r in sims])
        rows.append({"rule": name, "precision": prec, "recall": rec})
    table(rows, ["rule", "precision", "recall"])
    print("Checkpoint: 'all must pass' is precise but rejects half the right answers. Weighting each check by")
    print("how much it knows does as well as the best vote rule here, and needs no new rule when you add a check.")
    print("Real checks are not independent: two prompts to the same model fail together. Measure on labelled data.")

    title("Step 4: outcome check versus step-by-step (process) check")
    for i, (text, score) in enumerate(STEPS):
        mark = "  <- below threshold" if score < a.step_threshold else ""
        print(f"  step {i + 1}  {score:.2f}  {text}{mark}")
    bad = verify.first_bad_step([s for _, s in STEPS], a.step_threshold)
    print(f"\nAn outcome check sees only '{STEPS[-1][0]}' and a confident final step ({STEPS[-1][1]:.2f}).")
    print(f"A process check flags step {bad + 1}: the agent counted 2 nights instead of 1. The right refund is 200 QAR.")
    print("Checkpoint: where in your agent would you check steps, not just the final answer?")


if __name__ == "__main__":
    main()
