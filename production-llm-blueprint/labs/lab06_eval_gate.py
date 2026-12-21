"""Lab 6: the eval gate: pass rates, confidence with few cases, regressions and critical suites.

    python3 lab06_eval_gate.py
    python3 lab06_eval_gate.py --mine
"""

from _cli import load, parser, table, title
from fixtures import BASELINE, RULES, SUITES_BAD, SUITES_GOOD


def main(argv=None):
    a = parser(__doc__.splitlines()[0]).parse_args(argv)
    lab = load("lab06", a.mine)
    title("Step 1: how sure is a pass rate?")
    table([{"passed": p, "cases": n, "rate": p / n, "at least (95%)": lab.wilson_lower(p, n)}
           for p, n in [(9, 10), (45, 50), (90, 100), (900, 1000)]], ["passed", "cases", "rate", "at least (95%)"])
    print("Checkpoint: 90% on 10 cases and 90% on 1,000 cases are not the same evidence.")

    for name, suites in (("candidate A", SUITES_GOOD), ("candidate B", SUITES_BAD)):
        title(f"Step 2: the gate for {name}")
        table([{"suite": s, "rate": lab.pass_rate(r), "baseline": BASELINE.get(s, 0)} for s, r in suites.items()],
              ["suite", "rate", "baseline"])
        print("  decision:", lab.gate(suites, BASELINE, RULES))
    print("The eval harness uses this same gate: python3 ../evals/run_evals.py --target builtin")


if __name__ == "__main__":
    main()
