"""Lab 9: a compute budget for a coding agent, spending attempts where they help and stopping when tests pass.

    python3 lab09_compute_budget.py
    python3 lab09_compute_budget.py --budget 32 --tests "LLM judge"
"""

from _cli import parser, table, title
from sia import budget as bud
from sia.data import COST_PER_ATTEMPT, TASKS, VERIFIERS


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--budget", type=int, default=48, help="attempts to share across the eight tasks")
    p.add_argument("--tests", default="unit tests", choices=sorted(VERIFIERS), help="the check that decides what ships")
    a = p.parse_args(argv)
    ps = [t["p"] for t in TASKS]
    tests = VERIFIERS[a.tests]
    even = [a.budget // len(TASKS)] * len(TASKS)
    smart = bud.allocate(ps, a.budget)

    title(f"Step 1: share {a.budget} attempts across {len(TASKS)} tasks")
    rows = [{"task": t["id"], "level": t["level"], "p": t["p"], "even": e, "by gain": s}
            for t, e, s in zip(TASKS, even, smart)]
    table(rows, ["task", "level", "p", "even", "by gain"])
    print(f"Expected tasks with a right attempt: even {bud.expected_solved(ps, even):.2f}, "
          f"by gain {bud.expected_solved(ps, smart):.2f}")
    print("Checkpoint: why does the hardest task (T8) get fewer attempts than T7?")

    title(f"Step 2: four policies, checked by '{a.tests}', 300 simulated days")
    policies = [
        ("all at once, even", even, False),
        ("one at a time, stop on pass, even", even, True),
        ("one at a time, stop on pass, by gain", smart, True),
        ("one at a time, stop on pass, cap doubled", [2 * k for k in even], True),
    ]
    rows = []
    for name, ks, stop in policies:
        r = bud.run_policy(TASKS, ks, tests, stop)
        rows.append({"policy": name, "right": r["right"], "wrong": r["wrong"], "none": r["not_shipped"],
                     "attempts": r["attempts"], "dollars": r["attempts"] * COST_PER_ATTEMPT})
    table(rows, ["policy", "right", "wrong", "none", "attempts", "dollars"])
    print(f"Dollars use an invented ${COST_PER_ATTEMPT} per attempt.")
    print("Checkpoint: stopping on a pass halves the cost. What does doubling the cap buy, and what does it cost?")
    print("Checkpoint: 'wrong' rises with more attempts on hard tasks. Which number in the check causes that?")


if __name__ == "__main__":
    main()
