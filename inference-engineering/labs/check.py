"""Check your exercise answers. Each failure names the fix.

    python3 check.py lab02            # check exercises/lab02.py
    python3 check.py all              # check every lab
    python3 check.py lab02 --solution # check the reference answer instead
"""

from __future__ import annotations

import argparse
import importlib
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

# (function, args, expected, fix). Floats are compared with a relative tolerance of 1e-6.
CASES = {
    "lab01": [
        ("intensity", (2e12, 1e10), 200.0, "Divide FLOPs by bytes: flops / bytes_moved."),
        ("bound", (1.0, 295), "memory", "Below the ridge point the GPU waits on memory: return \"memory\"."),
        ("bound", (2000, 295), "compute", "At or above the ridge point return \"compute\"."),
        ("bound", (295, 295), "compute", "Exactly at the ridge point counts as \"compute\" (use >=)."),
        ("decode_floor_ms", (16.06e9, 3.35e12), 4.794029850746268,
         "Time = bytes / bandwidth, in seconds. Multiply by 1000 for milliseconds."),
    ],
    "lab02": [
        ("kv_bytes_per_token", (32, 8, 128, 2), 131072,
         "Multiply 2 (one K and one V) x layers x kv_heads x head_dim x bytes_per_value."),
        ("kv_bytes_per_token", (80, 8, 128, 1), 163840, "Same formula; fp8 is 1 byte per value."),
        ("max_concurrent", (51.9e9, 4096, 131072), 96,
         "Floor-divide the budget by (tokens_per_seq x bytes_per_token); a half sequence doesn't fit."),
        ("blocks_needed", (17, 16), 2, "Round up: a partly filled last block still takes a whole block (math.ceil)."),
        ("blocks_needed", (0, 16), 0, "Zero tokens need zero blocks."),
        ("blocks_needed", (32, 16), 2, "Exact multiples don't need an extra block: use math.ceil, not // + 1."),
    ],
    "lab03": [
        ("step_ms", (8, 4.8, 0.1), 5.6, "Weights are read once per step for everyone: weight_ms + batch x kv_ms_per_seq."),
        ("decode_throughput", (8, 5.6), 1428.5714285714287,
         "Each sequence gets one token per step: batch x 1000 / step_time_ms."),
        ("best_batch_under_tpot", (4.8, 0.1, 20), 152, "Find the largest batch whose step_ms is <= the target."),
        ("best_batch_under_tpot", (25, 0.1, 20), 0, "If batch 1 already misses the target, return 0."),
        ("best_batch_under_tpot", (1, 0.001, 20, 64), 64, "Never return more than max_batch."),
    ],
    "lab04": [
        ("weights_gb", (70.6e9, 4), 35.3, "params x bits / 8 gives bytes; divide by 1e9 for GB."),
        ("weights_gb", (8.03e9, 16), 16.06, "16 bits is 2 bytes per parameter."),
        ("expected_tokens", (0.8, 4), 3.3616, "Use (1 - alpha**(k+1)) / (1 - alpha)."),
        ("expected_tokens", (0.0, 4), 1.0, "With alpha 0 every draft is rejected; you still get the target's 1 token."),
        ("expected_tokens", (1.0, 4), 5.0, "With alpha 1 the formula divides by zero; return k + 1."),
        ("speedup", (0.8, 4, 0.05), 2.8013333333333335, "Divide expected_tokens by (1 + k x draft_cost)."),
    ],
    "lab05": [
        ("ttft", (10.0, [10.25, 10.3, 10.35]), 0.25, "First token time minus start: token_times[0] - start."),
        ("tpot", ([1.0, 1.1, 1.2, 1.3],), 0.1, "Use (last - first) / (n - 1); the first token isn't a gap."),
        ("tpot", ([1.0],), 0.0, "One token has no gaps; return 0.0 instead of dividing by zero."),
        ("percentile", ([4, 1, 3, 2], 50), 2, "Sort first, then take rank ceil(p/100 x n), counting from 1."),
        ("percentile", (list(range(1, 101)), 99), 99, "Rank 99 of 100 is the value 99 (index rank - 1)."),
        ("percentile", ([5], 1), 5, "With one value every percentile is that value (rank at least 1)."),
        ("meets_slo", (0.4, 0.03, 0.5, 0.05), True, "Both under target: True."),
        ("meets_slo", (0.6, 0.03, 0.5, 0.05), False, "A slow first token fails the request even if decode is fast."),
    ],
    "lab06": [
        ("api_cost_usd", (1_000_000, 100_000, 4.0, 20.0), 6.0, "Prices are per million: tokens x price / 1e6, input plus output."),
        ("cached_cost_usd", (1_000_000, 0, 0, 0, 4.0, 20.0), 0.2,
         "A cache read costs read_mult x the input price (0.05 x $4 = $0.20 per million)."),
        ("cached_cost_usd", (0, 1_000_000, 0, 0, 4.0, 20.0), 5.0, "A cache write costs write_mult x the input price."),
        ("cached_cost_usd", (0, 0, 1_000_000, 1_000_000, 4.0, 20.0), 24.0, "Uncached input and output use the normal prices."),
        ("self_hosted_per_mtok", (3.0, 1, 4000, 0.6), 0.3472222222222222,
         "Tokens per hour = tok/s x 3600 x utilization; dollars per hour / tokens per hour x 1e6."),
        ("self_hosted_per_mtok", (3.0, 2, 4000, 1.0), 0.41666666666666663, "Pay for every GPU: multiply the hourly price by n_gpus."),
    ],
    "lab07": [
        ("inputs_per_turn", (1000, 200, 50, 3), [1000, 1250, 1500], "Each turn adds the previous output and one tool result."),
        ("inputs_per_turn", (6300, 1200, 250, 1), [6300], "One turn reads just the prefix."),
        ("cacheable_share", ([1000, 1250, 1500], 1000), 0.8666666666666667,
         "Cached = prefix + every earlier turn's input; divide by the sum of all inputs."),
        ("replicas_needed", (52_083, 4000, 0.7), 19, "Round up peak / (replica tps x headroom); a part replica is a whole one."),
        ("replicas_needed", (2800, 4000, 0.7), 1, "Exactly at headroom needs 1 replica, not 2."),
    ],
    "lab08": [
        ("words", ("Check the cache - now.",), 4, "Count only pieces with a letter or digit: any(ch.isalnum() for ch in piece)."),
        ("words", ("Roll back to v2.1 if p99 > 2 s.",), 8, "Numbers and version strings are words too; only bare marks like > are not."),
        ("too_long", (20, True), False, "Exactly at the limit is fine: use >, not >=."),
        ("too_long", (21, True), True, "Procedural sentences have a 20-word limit."),
        ("too_long", (21, False), False, "Descriptive sentences have a 25-word limit, not 20."),
        ("adherence", ([False, True, False, False],), 0.75, "1 - (sentences with a violation) / (all sentences)."),
        ("adherence", ([],), 1.0, "No sentences: return 1.0 instead of dividing by zero."),
        ("reread_tokens", (100, 8), 2800, "Turn t's output is re-read on turns - t later turns: saved x turns x (turns - 1) / 2."),
        ("reread_tokens", (100, 1), 0, "With one turn nothing is read again."),
        ("net_saving_usd", (300, 300, 10.0, 0.10), 0.00297,
         "Saved output x output price minus instruction x instruction price, all divided by 1e6."),
        ("net_saving_usd", (10, 300, 10.0, 2.0), -0.0005, "Uncached, a 300-token rule that saves 10 tokens loses money: keep the sign."),
    ],
    "lab09": [
        ("value_per_task", (0.6, 12.0), 7.2, "Multiply the success rate by the value of one successful task."),
        ("value_per_task", (0.0, 12.0), 0.0, "A task that never succeeds is worth nothing, whatever a success is worth."),
        ("value_per_mtok", (7.2, 93_000), 77.41935483870968, "Divide the value by the tokens, then multiply by 1e6 for a million tokens."),
        ("value_per_mtok", (1.7, 2_650), 641.5094339622641, "Same formula: value / tokens x 1e6. Fewer tokens per task means more value per token."),
        ("daily_tokens", (5_000, 2, 3, 2_650), 79_500_000, "Multiply all four: users x sessions x tasks per session x tokens per task."),
        ("peak_tokens_per_s", (86_400_000, 3), 3000.0, "Divide by 86,400 seconds for the average per second, then multiply by the peak ratio."),
        ("gross_margin", (50_000, 11_868), 0.76264, "(revenue - cost) / revenue, as a fraction, not a percentage."),
        ("gross_margin", (50_000, 53_281), -0.06562, "When cost is above revenue the margin is negative: keep the sign."),
        ("max_cost_per_task", (0.25, 0.7), 0.075, "A 70% margin leaves 30% of the price for cost: price x (1 - target_margin)."),
        ("break_even_tasks", (10.0, 0.0125), 800, "Divide the seat price by the cost per task."),
        ("break_even_tasks", (10.0, 0.03), 333, "Round down with math.floor: task 334 would already cost more than the seat."),
    ],
    "lab10": [
        ("split_sentences", ("Give 2.5 mg daily. Stop before surgery.",), ["Give 2.5 mg daily.", "Stop before surgery."],
         "A dot inside \"2.5\" has no space after it: split only at [.!?] followed by a space and a capital or digit."),
        ("split_sentences", ("Dr. Patel checks it, e.g. at Week 4. Then stop.",), ["Dr. Patel checks it, e.g. at Week 4.", "Then stop."],
         "Do not split after a word in ABBREVIATIONS: compare the last word before the match, in lower case."),
        ("split_sentences", ("",), [], "Empty text has no sentences: return []."),
        ("banned_forms", ("administer",), ["administer", "administered", "administering", "administers"],
         "Add s, ed and ing to the word, and return the forms sorted."),
        ("banned_forms", ("evaluate",), ["evaluate", "evaluated", "evaluates", "evaluating"],
         "A word that ends in e adds d (not ed) and drops the e before ing."),
        ("banned_forms", ("assess",), ["assess", "assessed", "assesses", "assessing"], "A word that ends in s adds es, not s."),
        ("banned_forms", ("prior to",), ["prior to"], "A phrase with a space has only one form."),
        ("missing_terms", ("Give the study drug.", ["study drug", "Week 4"]), ["Week 4"], "Return the terms the draft does not contain."),
        ("missing_terms", ("Give the Study  Drug.", ["study drug"]), [], "Lower-case both and collapse spaces with \" \".join(text.split())."),
        ("grounded_terms", (["vaccine", "randomized controlled trial", "Vaccine"], "a treatment or vaccine"), ["vaccine"],
         "Drop terms that are not in the source, and drop a repeat that differs only in case."),
        ("route_after_linter", ({"status": "approved", "attempts": 3},), "__end__", "Check approval first: an approved last draft ends the graph."),
        ("route_after_linter", ({"status": "needs_revision", "attempts": 1},), "rewriter", "Drafts left: go back to the rewriter."),
        ("route_after_linter", ({"status": "needs_revision", "attempts": 3},), "human_review",
         "3 drafts written with max_attempts 3: no drafts left (use >=, not >)."),
        ("route_after_linter", ({"status": "needs_revision", "attempts": 2}, 2), "human_review", "Use the max_attempts argument, not a fixed 3."),
        ("route_after_linter", ({"status": "passed_linter", "attempts": 3},), "audit",
         "A draft that passed the linter goes on to the audit node, even on the last draft: check it before attempts."),
        ("cache_saving_usd", (902, 3, 2.0, 2.5, 0.10), 0.0029766,
         "Uncached: calls x prefix x input price. Cached: one write plus (calls - 1) reads. Subtract, divide by 1e6."),
        ("cache_saving_usd", (300, 3, 2.0, 2.5, 0.10), 0.0, "A prefix below min_cacheable is never cached: return 0.0."),
        ("cache_saving_usd", (902, 1, 2.0, 2.5, 0.10), -0.000451, "One call only writes the cache, which costs more: keep the sign."),
    ],
}


def same(a, b) -> bool:
    if isinstance(b, float) or isinstance(a, float):
        return isinstance(a, (int, float)) and not isinstance(a, bool) and math.isclose(a, b, rel_tol=1e-6, abs_tol=1e-12)
    return a == b


def check(lab: str, solution: bool = False) -> bool:
    pkg = "solutions" if solution else "exercises"
    mod = importlib.import_module(f"{pkg}.{lab}")
    ok = True
    for name, args, expected, fix in CASES[lab]:
        call = f"{name}({', '.join(repr(a) if not isinstance(a, list) or len(a) < 6 else '[...]' for a in args)})"
        try:
            got = getattr(mod, name)(*args)
        except NotImplementedError:
            print(f"  TODO  {name}() is not written yet in {pkg}/{lab}.py")
            ok = False
            break
        except Exception as e:  # show the learner the real error
            print(f"  FAIL  {call} raised {type(e).__name__}: {e}\n        Fix: {fix}")
            ok = False
            continue
        if same(got, expected):
            print(f"  pass  {call} -> {got!r}")
        else:
            print(f"  FAIL  {call} -> {got!r}, expected {expected!r}\n        Fix: {fix}")
            ok = False
    return ok


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Check lab exercises.")
    p.add_argument("lab", help="lab01 ... lab10, or all")
    p.add_argument("--solution", action="store_true", help="check the reference solution instead")
    a = p.parse_args(argv)
    labs = sorted(CASES) if a.lab == "all" else [a.lab]
    if any(l not in CASES for l in labs):
        p.error(f"unknown lab {a.lab!r}; choose from {', '.join(sorted(CASES))} or all")
    results = {}
    for lab in labs:
        print(f"{lab} ({'solution' if a.solution else 'your exercise'})")
        results[lab] = check(lab, a.solution)
    passed = sum(results.values())
    print(f"\n{passed}/{len(results)} labs pass." + ("" if passed == len(results) else " Read the TODO and Fix lines above."))
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
