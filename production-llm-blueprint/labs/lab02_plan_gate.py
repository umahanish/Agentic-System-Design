"""Lab 2: the plan gate. Read a Terraform plan as data and block the risky changes.

    python3 lab02_plan_gate.py
    python3 lab02_plan_gate.py --environment dev --mine
"""

from _cli import load, parser, title
from fixtures import PLAN_OK, PLAN_RISKY


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--environment", default="prod", choices=["dev", "staging", "prod"])
    a = p.parse_args(argv)
    lab = load("lab02", a.mine)
    for name, plan in (("a safe plan", PLAN_OK), ("a risky plan", PLAN_RISKY)):
        title(f"{name} in {a.environment}")
        print("  changes:", lab.summary(plan))
        verdict, found = lab.gate(plan, a.environment)
        print(f"  gate: {verdict.upper()}")
        for v in found:
            print("   -", v)
    print("\nCheckpoint: run it with --environment dev. Which rules stop applying, and why is that acceptable?")
    print("The same rules run in the pipeline: python3 ../tools/plan_gate.py plan.json --environment prod")


if __name__ == "__main__":
    main()
