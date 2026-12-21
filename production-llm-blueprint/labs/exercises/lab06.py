"""Exercise for lab 6 (step 12): the eval gate. A new model, prompt or guardrail version ships only when its eval
results are good enough, no worse than what runs today, and perfect on the cases that must never fail."""

import math


def pass_rate(results: list) -> float:
    """Share of True in a list of case results. An empty list is 0.0.
    Example: pass_rate([True, True, False, True]) -> 0.75"""
    raise NotImplementedError("TODO: write pass_rate()")


def wilson_lower(passed: int, total: int, z: float = 1.96) -> float:
    """Lower end of the Wilson score interval: the pass rate you can be fairly sure of with few cases.
    0.0 when total is 0.
    Example: wilson_lower(48, 50) -> 0.8654 (rounded): 96% on 50 cases is "at least about 87%" """
    raise NotImplementedError("TODO: write wilson_lower()")


def regressed(candidate: float, baseline: float, tolerance: float) -> bool:
    """True when the candidate's pass rate is more than `tolerance` below the baseline's.
    Example: regressed(0.90, 0.95, 0.02) -> True"""
    raise NotImplementedError("TODO: write regressed()")


def gate(suites: dict, baseline: dict, rules: dict) -> tuple:
    """Decide ("promote", []) or ("block", reasons). suites: name -> list of case results.
    rules: name -> {"min": rate, "critical": bool, "tolerance": rate (default 0.02)}.
    Reasons, sorted:
      "missing:<suite>"             a suite in rules has no results
      "critical:<suite>"            a critical suite is below 100%
      "below-min:<suite>"           the pass rate is below min
      "regressed:<suite>"           regressed() against baseline[suite] (when the baseline has it)
    Example: gate({"golden": [True]}, {}, {"golden": {"min": 0.9}}) -> ("promote", [])"""
    raise NotImplementedError("TODO: write gate()")
