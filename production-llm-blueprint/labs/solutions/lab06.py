"""Lab 6 (step 12): the eval gate. A new model, prompt or guardrail version ships only when its eval
results are good enough, no worse than what runs today, and perfect on the cases that must never fail."""

import math


def pass_rate(results: list) -> float:
    """Share of True in a list of case results. An empty list is 0.0.
    Example: pass_rate([True, True, False, True]) -> 0.75"""
    return sum(1 for r in results if r) / len(results) if results else 0.0


def wilson_lower(passed: int, total: int, z: float = 1.96) -> float:
    """Lower end of the Wilson score interval: the pass rate you can be fairly sure of with few cases.
    0.0 when total is 0.
    Example: wilson_lower(48, 50) -> 0.8654 (rounded): 96% on 50 cases is "at least about 87%" """
    if total == 0:
        return 0.0
    p = passed / total
    centre = p + z * z / (2 * total)
    spread = z * math.sqrt(p * (1 - p) / total + z * z / (4 * total * total))
    return (centre - spread) / (1 + z * z / total)


def regressed(candidate: float, baseline: float, tolerance: float) -> bool:
    """True when the candidate's pass rate is more than `tolerance` below the baseline's.
    Example: regressed(0.90, 0.95, 0.02) -> True"""
    return candidate < baseline - tolerance - 1e-12


def gate(suites: dict, baseline: dict, rules: dict) -> tuple:
    """Decide ("promote", []) or ("block", reasons). suites: name -> list of case results.
    rules: name -> {"min": rate, "critical": bool, "tolerance": rate (default 0.02)}.
    Reasons, sorted:
      "missing:<suite>"             a suite in rules has no results
      "critical:<suite>"            a critical suite is below 100%
      "below-min:<suite>"           the pass rate is below min
      "regressed:<suite>"           regressed() against baseline[suite] (when the baseline has it)
    Example: gate({"golden": [True]}, {}, {"golden": {"min": 0.9}}) -> ("promote", [])"""
    reasons = []
    for name, rule in rules.items():
        results = suites.get(name)
        if not results:
            reasons.append(f"missing:{name}")
            continue
        rate = pass_rate(results)
        if rule.get("critical") and rate < 1.0:
            reasons.append(f"critical:{name}")
        if rate < rule.get("min", 0.0):
            reasons.append(f"below-min:{name}")
        if name in baseline and regressed(rate, baseline[name], rule.get("tolerance", 0.02)):
            reasons.append(f"regressed:{name}")
    reasons.sort()
    return ("block" if reasons else "promote", reasons)
