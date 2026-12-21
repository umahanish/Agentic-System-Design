"""Lab 2: choosing the answer, majority vote against voting among the attempts that pass a check.

    python3 lab02_choosing_the_answer.py
    python3 lab02_choosing_the_answer.py --verifier "LLM judge" --task T7
"""

from _cli import parser, table, title
from sia import sampling, select
from sia.data import TASKS, VERIFIERS

KS = [1, 8, 64]
SHOWN = ["T1", "T4", "T7", "T8"]


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--verifier", default="unit tests", choices=sorted(VERIFIERS), help="the check used to pick")
    p.add_argument("--task", default="T7", help="task for step 1")
    a = p.parse_args(argv)
    v = VERIFIERS[a.verifier]
    task = next(t for t in TASKS if t["id"] == a.task)

    title(f"Step 1: eight attempts at {task['id']} '{task['title']}' (p = {task['p']})")
    ans = sampling.attempts(task, 8, seed=4)
    print("  attempts:", ", ".join(ans))
    print(f"  majority vote picks: {select.majority_vote(ans)}")
    print("Checkpoint: a right answer (OK) is there. Why does the vote miss it?")

    title(f"Step 2: coverage, vote and '{a.verifier}' (passes right {v['tpr']:.0%}, wrong {v['fpr']:.0%})")
    rows = []
    for t in (t for t in TASKS if t["id"] in SHOWN):
        for k in KS:
            r = select.selection_rates(t, k, v, trials=300)
            rows.append({"task": t["id"], "k": k, "coverage": r["coverage"], "vote": r["vote"],
                         "check": r["check"], "gap": r["coverage"] - r["check"]})
    table(rows, ["task", "k", "coverage", "vote", "check", "gap"])
    print("Checkpoint: on which tasks does the vote get worse as k grows, and why?")
    print("Checkpoint: the gap between coverage and the checked pick is the generation-verification gap.")

    title("Step 3: the same hard task with each check at k = 64")
    rows = []
    for name, ver in VERIFIERS.items():
        r = select.selection_rates(task, 64, ver, trials=300)
        rows.append({"check": name, "tpr": ver["tpr"], "fpr": ver["fpr"], "coverage": r["coverage"], "picked right": r["check"]})
    table(rows, ["check", "tpr", "fpr", "coverage", "picked right"])
    print("Checkpoint: the false-pass rate (fpr), not the pass rate on right answers, sets the ceiling.")


if __name__ == "__main__":
    main()
