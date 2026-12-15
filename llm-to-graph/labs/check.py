"""Check your exercise answers. Each failure names the fix.

    python3 check.py              # check exercises/lab01.py
    python3 check.py --solution   # check the reference answer instead
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from exercises import lab01 as exercise_lab01  # noqa: E402
from solutions import lab01 as solution_lab01  # noqa: E402

PACKAGES = {"exercises": {"lab01": exercise_lab01}, "solutions": {"lab01": solution_lab01}}

ROUTES = dict.fromkeys(("password", "vpn"), "resolve")

# (function, args, expected, fix). Floats are compared with a relative tolerance of 1e-6.
CASES = {
    "lab01": [
        ("cost_usd", (1_000_000, 100_000, 2.0, 10.0), 3.0, "Prices are per million: (in x price_in + out x price_out) / 1e6."),
        ("cost_usd", (2_040, 220, 2.0, 10.0), 0.00628, "Same formula for one prompt-stage call: 2,040 in, 220 out."),
        ("agreement", (["correct", "correct", "wrong", "correct"],), 0.75, "Count the most common result and divide by the runs."),
        ("agreement", (["a", "b", "c"],), 1 / 3, "With three different results the most common one appears once."),
        ("agreement", ([],), 1.0, "No runs disagree: return 1.0 instead of dividing by zero."),
        ("loop_worst_case_calls", (10, 2), 33, "Each attempt is agent_steps + checker_calls calls; there are retries + 1 attempts."),
        ("loop_worst_case_calls", (10, 0), 11, "With no retries there is still one attempt, and it is still checked."),
        ("loop_worst_case_calls", (6, 2, 2), 24, "Use the checker_calls argument, not a fixed 1."),
        ("loop_success", (0.8, 1.0, 0), 0.8, "With no retries the loop is as good as one attempt: p."),
        ("loop_success", (0.8, 1.0, 2), 0.992, "A perfect checker: 0.8 + 0.2 x 0.8 + 0.04 x 0.8."),
        ("loop_success", (0.8, 0.5, 2), 0.888, "A wrong attempt is retried only when caught: multiply (1 - p) by catch each time."),
        ("loop_success", (0.8, 0.0, 5), 0.8, "A checker that catches nothing makes retries useless."),
        ("route", ("vpn", ROUTES), "resolve", "Look the category up in routes."),
        ("route", ("software", ROUTES), "human", "No edge for this category: return the fallback, never a guess."),
        ("route", ("software", ROUTES, "triage_queue"), "triage_queue", "Use the fallback argument, not a fixed \"human\"."),
        ("choose_stage", (False, False, False, False, False), "llm", "No context and no tools: one model call is enough."),
        ("choose_stage", (True, False, True, True, True), "prompt", "No tools: stop at the prompt, whatever else is true."),
        ("choose_stage", (True, True, True, True, False), "graph", "Tools and known steps: draw the graph."),
        ("choose_stage", (True, True, False, False, True), "graph", "A policy that must hold every run belongs in code: graph."),
        ("choose_stage", (True, True, True, False, False), "loop", "Tools, unknown steps, checkable result: loop."),
        ("choose_stage", (True, True, False, False, False), "agent", "Tools, unknown steps, nothing to check against: agent."),
    ],
}


def same(a, b) -> bool:
    if isinstance(a, float) or isinstance(b, float):
        try:
            return math.isclose(float(a), float(b), rel_tol=1e-6, abs_tol=1e-12)
        except (TypeError, ValueError):
            return False
    return a == b


def check(lab: str, package: str) -> int:
    functions = vars(PACKAGES[package][lab])
    failed = 0
    for name, args, expected, fix in CASES[lab]:
        try:
            got = functions[name](*args)
        except NotImplementedError:
            print(f"TODO  {name}{args}: not written yet")
            failed += 1
            continue
        except Exception as exc:  # show the learner the error, keep checking
            print(f"FAIL  {name}{args}: raised {type(exc).__name__}: {exc}\n      Fix: {fix}")
            failed += 1
            continue
        if same(got, expected):
            print(f"PASS  {name}{args} = {expected!r}")
        else:
            print(f"FAIL  {name}{args} = {got!r}, expected {expected!r}\n      Fix: {fix}")
            failed += 1
    total = len(CASES[lab])
    print(f"\n{lab}: {total - failed} of {total} passed")
    return failed


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Check your lab exercises.")
    p.add_argument("--solution", action="store_true", help="check the reference solution")
    a = p.parse_args(sys.argv[1:] if argv is None else argv)
    package = "solutions" if a.solution else "exercises"
    return 1 if check("lab01", package) else 0


if __name__ == "__main__":
    sys.exit(main())
