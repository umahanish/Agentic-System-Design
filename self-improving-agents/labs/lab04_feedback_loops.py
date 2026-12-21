"""Lab 4: learning from feedback, a repair loop that runs the tests, reads the error and tries again.

    python3 lab04_feedback_loops.py
    python3 lab04_feedback_loops.py --q 0.5 --rounds 5 --tests "LLM judge"
"""

from _cli import bar, parser, table, title
from sia import repair
from sia.data import VERIFIERS


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--p0", type=float, default=0.25, help="chance the first attempt is right")
    p.add_argument("--q", type=float, default=0.35, help="chance one repair round, with the error message, fixes it")
    p.add_argument("--rounds", type=int, default=3, help="most repair rounds before giving up")
    p.add_argument("--tests", default="unit tests", choices=sorted(VERIFIERS), help="the check run each round")
    a = p.parse_args(argv)
    tests = VERIFIERS[a.tests]

    title("Step 1: one repair loop, written as a ReAct trace")
    for row in repair.run_loop(a.p0, a.q, a.rounds, tests, seed=2):
        r = row["round"]
        print(f"  Thought {r}: {'write a fix' if r == 0 else 'the error says the test expects a UTC time; change the parser'}")
        print(f"  Action  {r}: run_tests()")
        print(f"  Observe {r}: {'all tests pass' if row['tests_pass'] else 'FAILED test_rebook_timezone: expected 07:10, got 10:10'}"
              f"   (really {'right' if row['right'] else 'wrong'})")
    print("Checkpoint: the agent only sees the Observe line. It never sees the '(really ...)' part.")

    title("Step 2: P(fixed by round r) = 1 - (1 - p0)(1 - q)^r")
    for r in range(0, 7):
        fb = repair.success_after(a.p0, a.q, r)
        blind = repair.success_after(a.p0, a.p0, r)
        print(f"  r = {r}  with the error {fb:6.1%} {bar(fb, 1, 25):25}  blind retry {blind:6.1%}")
    print("Checkpoint: feedback is worth it only when q is above p0. What makes an error message useful?")

    title(f"Step 3: 1,000 loops with '{a.tests}' as the check, up to {a.rounds} repairs")
    rows = []
    for label, q in (("repair with the error", a.q), ("blind retry", a.p0)):
        s = repair.loop_stats(a.p0, q, a.rounds, tests)
        rows.append({"loop": label, "shipped right": s["shipped_right"], "shipped wrong": s["shipped_wrong"],
                     "gave up": s["gave_up"], "attempts": s["attempts"]})
    table(rows, ["loop", "shipped right", "shipped wrong", "gave up", "attempts"])
    print("Checkpoint: 'shipped wrong' is the tests being fooled. Run again with --tests \"LLM judge\".")
    print("Design: cap the rounds, log every observation, and send 'gave up' cases to a person.")


if __name__ == "__main__":
    main()
