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

# lab -> [(function, args, expected, fix)]. Numbers match to 6 significant figures; tuples and lists item by item.
TREE = {"s": [("a", 0.6), ("b", 0.4)], "a": [("c", 0.9), ("d", 0.5)], "b": [("e", 0.3)]}
CASES = {
    "lab01": [
        ("coverage", (0.25, 1), 0.25, "One attempt: coverage is just p."),
        ("coverage", (0.25, 4), 0.68359375, "1 - (1 - p) ** k: the chance that NOT all k attempts fail."),
        ("coverage", (0.0, 50), 0.0, "An attempt that is never right stays at 0, however many you make."),
        ("samples_needed", (0.25, 0.9), 9, "Increase k from 1 until coverage(p, k) reaches the target."),
        ("samples_needed", (0.7, 0.7), 1, "Reaching the target exactly counts: use >=, not >."),
        ("attempts_cost", (8, 2000, 15.0), 0.24, "k x tokens x price per million / 1,000,000."),
        ("k_for_budget", (1.0, 2000, 15.0), 33, "Divide the budget by the cost of one attempt and round down."),
    ],
    "lab02": [
        ("majority_vote", (["a", "b", "a"],), "a", "Count each answer and return the most common."),
        ("majority_vote", (["b", "a", "a", "b", "c"],), "b", "Tie between a and b: b appeared first, so b wins."),
        ("pick_with_check", (["x", "y", "x"], [False, True, False]), "y",
         "Vote only among answers whose check passed: here just y."),
        ("pick_with_check", (["x", "y", "x"], [False, False, False]), "x", "Nothing passed: fall back to voting among all."),
        ("pick_with_check", (["w", "ok", "w", "ok", "w"], [True, True, False, True, False]), "ok",
         "Kept answers are w, ok, ok: ok wins the vote among the passing ones."),
        ("selection_gap", (0.97, 0.45), 0.52, "Coverage minus how often the picker was right."),
    ],
    "lab03": [
        ("weight", (0.9, 0.05, True), 2.890372, "A pass adds log(tpr / fpr)."),
        ("weight", (0.9, 0.05, False), -2.251292, "A fail adds log((1 - tpr) / (1 - fpr)): a negative number."),
        ("weight", (0.98, 0.6, True), 0.490623, "A check that passes almost everything moves you very little."),
        ("combine", (0.3, [(0.9, 0.05, True)]), 0.885246, "Prior log-odds plus the weight, then 1 / (1 + e^-z)."),
        ("combine", (0.3, []), 0.3, "No checks: the answer is the prior."),
        ("combine", (0.3, [(0.9, 0.05, True), (0.8, 0.25, False)]), 0.672897,
         "Add one weight per check, passed or failed."),
        ("first_bad_step", ([0.9, 0.2, 0.1], 0.5), 1, "Return the first index below the threshold, not the lowest score."),
        ("first_bad_step", ([0.9, 0.8], 0.5), -1, "Every step is fine: return -1."),
    ],
    "lab04": [
        ("success_after", (0.25, 0.35, 0), 0.25, "No repairs: just the first attempt."),
        ("success_after", (0.25, 0.35, 2), 0.683125, "1 - (1 - p0) * (1 - q) ** rounds."),
        ("rounds_needed", (0.25, 0.35, 0.9, 10), 5, "Try r = 0, 1, 2 ... and return the first that reaches the target."),
        ("rounds_needed", (0.95, 0.35, 0.9, 10), 0, "The first attempt alone already reaches 90%: 0 rounds."),
        ("rounds_needed", (0.1, 0.05, 0.99, 3), -1, "Not reachable within max_rounds: return -1."),
        ("loop_outcome", ([False, False, True], 5), (3, True), "Stop at the first pass: three attempts used."),
        ("loop_outcome", ([False, False, False, True], 2), (3, False), "Only attempts 0 to max_rounds count: 3 attempts, not shipped."),
    ],
    "lab05": [
        ("greedy_path", (TREE, "s"), ["s", "a", "c"], "At each node take the child with the highest estimate."),
        ("greedy_path", ({"s": [("a", 0.5), ("b", 0.5)]}, "s"), ["s", "a"], "A tie goes to the child listed first."),
        ("beam_leaves", (TREE, "s", 1), ["c"], "Width 1 keeps one path per depth, like greedy."),
        ("beam_leaves", (TREE, "s", 2), ["c", "d"], "Width 2 keeps a and b, then the two best of c, d, e."),
        ("beam_leaves", (TREE, "s", 3), ["c", "d", "e"], "Width 3 keeps every child here."),
        ("best_leaf", (["c", "d", "e"], {"c": 0.1, "e": 0.9}), "e", "Use the checked reward, not the estimate."),
        ("best_leaf", (["c", "d"], {}), "c", "Missing rewards count as 0; a tie keeps the first leaf."),
    ],
    "lab06": [
        ("keep_verified", ([("a", True), ("b", False), ("c", True)],), ["a", "c"], "Keep names whose check passed, in order."),
        ("purity", (["a", "b", "c", "d"], {"a", "b", "c"}), 0.75, "Right ones among the kept, divided by the number kept."),
        ("purity", ([], {"a"}), 0.0, "Nothing kept: return 0.0, do not divide by zero."),
        ("select_top", ([("b", 2), ("a", 2), ("c", 5)], 2), ["c", "a"], "Sort by score, highest first; ties by name."),
        ("stalled", ([1.0, 2.0, 2.0, 2.0], 2), True, "The last two generations did not beat 2.0."),
        ("stalled", ([1.0, 2.0, 2.0, 3.0], 2), False, "3.0 is a new best: not stalled."),
        ("stalled", ([1.0, 1.0], 2), False, "Too few generations to judge: return False."),
    ],
    "lab07": [
        ("tokens", ("my booking is QX7H2P",), 4, "One token per word: len(text.split())."),
        ("fit_context", ([("system", "be brief"), ("user", "a b c"), ("user", "d")], 3),
         ([("system", "be brief"), ("user", "d")], [("user", "a b c")]), "Archive the oldest non-system message until it fits."),
        ("fit_context", ([("system", "be brief"), ("user", "a")], 10),
         ([("system", "be brief"), ("user", "a")], []), "Already fits: archive nothing."),
        ("fit_context", ([("system", "a b c d")], 2), ([("system", "a b c d")], []),
         "Never archive the system message, even when it alone is over budget."),
        ("recall", ([("user", "my bag"), ("user", "my booking QX7")], "booking QX7", 1), ["my booking QX7"],
         "Score each archived text by shared lowercase words; keep the top k."),
        ("recall", ([("user", "red car"), ("user", "red bus")], "red", 2), ["red car", "red bus"], "Ties: older first."),
        ("recall", ([("user", "red car")], "blue", 2), [], "Skip messages that share no words."),
    ],
    "lab08": [
        ("chain_success", (0.95, 20), 0.358486, "p ** n: every step must succeed."),
        ("max_steps", (0.99, 0.5), 68, "Largest n with p ** n >= target: floor(log(target) / log(p))."),
        ("max_steps", (0.9, 0.9), 1, "Exactly at the target counts: one step of 90% reaches 90%."),
        ("horizon_minutes", (-1.0, 5.0), 32.0, "50% is where a * x + b = 0, so x = -b / a; minutes = 2 ** x."),
        ("win_rate", (["win", "tie", "loss", "loss"],), 0.375, "Wins plus half the ties, divided by all comparisons."),
    ],
    "lab09": [
        ("marginal_gain", (0.5, 1), 0.25, "p * (1 - p) ** k."),
        ("marginal_gain", (0.9, 3), 0.0009, "An easy task gains almost nothing from a fourth attempt."),
        ("allocate", ([0.9, 0.3], 4), [1, 3], "Start everyone at 1, then give each spare attempt to the biggest gain."),
        ("allocate", ([0.5, 0.5], 3), [2, 1], "A tie goes to the lower index."),
        ("expected_solved", ([0.5, 0.5], [1, 2]), 1.25, "Add up 1 - (1 - p) ** k over the tasks."),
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
    ap.add_argument("lab", help="lab01 ... lab09, or all")
    ap.add_argument("--solution", action="store_true", help="check the reference answer instead")
    opts = ap.parse_args(argv)
    labs = sorted(CASES) if opts.lab == "all" else [opts.lab]
    unknown = [lab for lab in labs if lab not in CASES]
    if unknown:
        ap.error(f"unknown lab {opts.lab!r}: choose lab01 to lab09, or all")
    ok = 0
    for lab in labs:
        print(f"{lab} ({'reference solution' if opts.solution else 'your exercise'})")
        ok += check(lab, opts.solution)
    print(f"\n{ok} of {len(labs)} labs pass." + ("" if ok == len(labs) else " Read the TODO and Fix lines above."))
    return 0 if ok == len(labs) else 1


if __name__ == "__main__":
    sys.exit(main())
