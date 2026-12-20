"""Check your exercise answers. Every failure prints a Fix: line.

    python3 check.py lab01            # check exercises/lab01.py
    python3 check.py all              # check every lab
    python3 check.py lab01 --solution # check the reference answer instead
"""

from __future__ import annotations

import argparse
import importlib
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))



def square(t: float) -> float:
    """A function for numeric_derivative to differentiate: its slope at 3 is 6."""
    return t * t


# lab -> [(function, args, expected, fix)]. Numbers match to 6 significant figures; tuples and lists item by item.
CASES = {
    "lab01": [
        ("dot", ([3, 4], [4, 3]), 24, "Multiply matching elements and add them up: sum(x * y for x, y in zip(a, b))."),
        ("norm", ([3, 4],), 5.0, "Square root of the sum of squares: math.sqrt(3*3 + 4*4)."),
        ("cosine", ([3, 4], [4, 3]), 0.96, "Divide the dot product by the product of the two norms."),
        ("cosine", ([1, 1], [10, 10]), 1.0, "Same direction scores 1.0 whatever the lengths."),
        ("cosine", ([0, 0], [1, 2]), 0.0, "A zero vector has no direction: return 0.0 instead of dividing by zero."),
        ("top_k", ([1, 0], {"a": [0, 1], "b": [2, 0], "c": [1, 1]}, 2), ["b", "c"],
         "Sort ids by cosine, highest first, and keep the first k."),
        ("top_k", ([1, 0], {"z": [1, 0], "a": [5, 0]}, 2), ["a", "z"], "Equal scores: order the tied ids alphabetically."),
    ],
    "lab02": [
        ("euclidean", ([0, 0], [3, 4]), 5.0, "sqrt of the sum of squared differences."),
        ("majority_vote", (["a", "b", "b"],), "b", "Count each label and return the most common."),
        ("majority_vote", (["a", "b"],), "a", "On a tie return the tied label that comes first (the nearest)."),
        ("majority_vote", (["c", "a", "a", "c", "b"],), "c", "Tie between c and a: c appears first, so c wins."),
        ("knn_predict", ([0, 0], [[1, 0], [5, 5], [0, 2]], ["x", "y", "z"], 1), "x", "k = 1: the single nearest point decides."),
        ("knn_predict", ([0, 0], [[1, 0], [5, 5], [0, 2], [6, 5]], ["x", "y", "y", "y"], 3), "y",
         "Sort points by distance, take the first k labels, then vote."),
    ],
    "lab03": [
        ("center", ([[1, 2], [3, 6]],), ([[-1.0, -2.0], [1.0, 2.0]], [2.0, 4.0]),
         "Compute the mean of each column, then subtract it from every point. Return (centred, mean)."),
        ("project", ([3, 4], [1, 1], [0.6, 0.8]), 3.6, "Subtract the mean, then take the dot product with v."),
        ("project", ([1, 1], [1, 1], [0.6, 0.8]), 0.0, "The mean itself projects to 0."),
        ("components_needed", ([6, 3, 1], 0.9), 2, "Add variances largest first until the share reaches the target."),
        ("components_needed", ([1, 3, 6], 0.6), 1, "Sort largest first: 6 of 10 already reaches 60%."),
        ("components_needed", ([5, 5], 1.0), 2, "A 100% target needs every component."),
    ],
    "lab04": [
        ("evidence", (0.1, 2 / 3, 1 / 9), 1 / 6, "P(B) = P(B|A)P(A) + P(B|not A)(1 - P(A))."),
        ("posterior", (0.1, 2 / 3, 1 / 9), 0.4, "Divide P(B|A)P(A) by P(B)."),
        ("posterior", (0.005, 0.95, 0.02), 0.192698, "Rare attacks: most alarms are false. Check you use 1 - prior for the clean share."),
        ("alerts", (10000, 0.005, 0.95, 0.02), (47.5, 199.0), "True = recall x attacks; false = FPR x clean items."),
    ],
    "lab05": [
        ("sigmoid", (0,), 0.5, "1 / (1 + e^-z): at z = 0 that is 1/2."),
        ("sigmoid", (2,), 0.880797, "Use math.exp(-z)."),
        ("sigmoid", (-1000,), 0.0, "For negative z compute e^z / (1 + e^z), so math.exp never overflows."),
        ("predict_proba", (3, 1.1, -3.0), 0.574443, "z = w x + b first, then the sigmoid."),
        ("decide", (0.8, 0.8), "person", "At the threshold counts as escalate: use >=."),
        ("decide", (0.79, 0.8), "agent", "Below the threshold the agent keeps the ticket."),
    ],
    "lab06": [
        ("entropy", ([0.25, 0.25, 0.25, 0.25],), 2.0, "-sum(p * log2(p)): four equal outcomes are 2 bits."),
        ("entropy", ([1.0, 0.0],), 0.0, "Skip p = 0: math.log2(0) is an error, and the term is 0 anyway."),
        ("binary_entropy", (0.5,), 1.0, "Entropy of [p, 1 - p]."),
        ("binary_entropy", (0.802,), 0.717910, "Entropy of [0.802, 0.198]."),
        ("cross_entropy_bits", (1, [0.5, 0.25, 0.25]), 2.0, "-log2 of the probability at true_index."),
        ("should_ask_person", ([0.5, 0.5], 1.0), False, "Exactly at the limit is fine: use >, not >=."),
        ("should_ask_person", ([0.4, 0.4, 0.2], 1.0), True, "1.52 bits is above 1.0: ask a person."),
    ],
    "lab07": [
        ("predict", (500, 0.012, 0.4), 6.4, "w x + b."),
        ("mse", ([1, 2], [2, 2], 1, 0), 0.5, "Average of squared errors: ((1-2)^2 + (2-2)^2) / 2."),
        ("fit_line", ([0, 1, 2], [1, 3, 5]), (2.0, 1.0), "w = cov(x, y) / var(x); b = mean(y) - w mean(x)."),
        ("fit_line", ([1, 2, 3, 4], [2, 4, 5, 4]), (0.7, 2.0), "Subtract the means before multiplying."),
    ],
    "lab08": [
        ("dj_dw", ([1, 2], [2, 4], 1, 0), -5.0, "(2/n) sum x_i (y_hat_i - y_i). Keep the x_i inside the sum."),
        ("dj_db", ([1, 2], [2, 4], 1, 0), -3.0, "(2/n) sum (y_hat_i - y_i). No x_i here."),
        ("dj_db", ([1, 2], [3, 5], 2, 1), 0.0, "On the exact line every error is 0, so the slope is 0."),
        ("numeric_derivative", (square, 3.0), 6.0, "(f(x + h) - f(x - h)) / (2 h)."),
    ],
    "lab09": [
        ("step", (1.0, 1.0, 2.0, -4.0, 0.1), (0.8, 1.4), "Subtract lr x gradient: a negative gradient moves the value up."),
        ("descend", ([0, 1, 2], [1, 3, 5], 0.1, 2000), (2.0, 1.0), "Recompute both gradients from the errors at every step."),
        ("descend", ([0, 1, 2], [1, 3, 5], 0.1, 0), (0.0, 0.0), "Zero steps: return the start, w = b = 0."),
        ("diverged", ([5.0, 9.0, 30.0],), True, "Compare the last loss with the first."),
        ("diverged", ([5.0, 6.0, 1.0],), False, "One bump on the way down is not divergence."),
    ],
    "lab10": [
        ("route", ([0.9, 0.1], ["billing", "access"], 0.1, 0.5), "billing", "Sure router, no article: route to the top intent."),
        ("route", ([0.9, 0.1], ["billing", "access"], 0.85, 0.95), "person", "Check p_person first: it beats a good article."),
        ("route", ([0.5, 0.5], ["billing", "access"], 0.1, 0.5), "billing", "1.0 bit is not above 1.0; on a tie take the first intent."),
        ("route", ([0.4, 0.4, 0.2], ["a", "b", "c"], 0.1, 0.99), "person", "1.52 bits is above the limit: a person, even with a good article."),
        ("route", ([0.9, 0.1], ["billing", "access"], 0.1, 0.92), "answer", "A sure router and an article at or above answer_at: answer."),
        ("route", ([0.9, 0.1], ["billing", "access"], 0.5, 0.5, 1.0, 0.5), "person", "Use the escalate_at argument, not a fixed 0.8."),
    ],
}


def matches(got, want) -> bool:
    """Equal, with numbers compared to 6 significant figures and sequences item by item."""
    if isinstance(want, (list, tuple)):
        return isinstance(got, (list, tuple)) and len(got) == len(want) and all(map(matches, got, want))
    if isinstance(want, bool) or isinstance(got, bool):
        return got is want
    if isinstance(want, (int, float)):
        return isinstance(got, (int, float)) and math.isclose(got, want, rel_tol=1e-6, abs_tol=1e-6)
    return got == want


def describe_call(name: str, args: tuple) -> str:
    shown = ", ".join("f" if callable(x) else repr(x) for x in args)
    return f"{name}({shown})"


def check(lab: str, solution: bool = False) -> bool:
    """Run every case for one lab. True when all pass."""
    package = "solutions" if solution else "exercises"
    module = importlib.import_module(f"{package}.{lab}")
    passed = True
    for name, args, want, fix in CASES[lab]:
        call = describe_call(name, args)
        try:
            got = getattr(module, name)(*args)
        except NotImplementedError:
            print(f"  TODO  {name}() in {package}/{lab}.py is not written yet")
            return False
        except Exception as exc:  # noqa: BLE001 - show the learner their own error
            print(f"  FAIL  {call} raised {type(exc).__name__}: {exc}\n        Fix: {fix}")
            passed = False
            continue
        if matches(got, want):
            print(f"  pass  {call} -> {got!r}")
        else:
            print(f"  FAIL  {call} -> {got!r}, expected {want!r}\n        Fix: {fix}")
            passed = False
    return passed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Check the lab exercises.")
    ap.add_argument("lab", help="lab01 ... lab10, or all")
    ap.add_argument("--solution", action="store_true", help="check the reference answer instead")
    opts = ap.parse_args(argv)
    labs = sorted(CASES) if opts.lab == "all" else [opts.lab]
    unknown = [lab for lab in labs if lab not in CASES]
    if unknown:
        ap.error(f"unknown lab {opts.lab!r}: choose lab01 to lab10, or all")
    ok = 0
    for lab in labs:
        print(f"{lab} ({'reference solution' if opts.solution else 'your exercise'})")
        ok += check(lab, opts.solution)
    print(f"\n{ok} of {len(labs)} labs pass." + ("" if ok == len(labs) else " Read the TODO and Fix lines above."))
    return 0 if ok == len(labs) else 1


if __name__ == "__main__":
    sys.exit(main())
