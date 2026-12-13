#!/usr/bin/env python3
"""Run the eval harness: every demo scenario, graded by code, with a pass rate.

    python run_evals.py                         # reference solution, mock model
    python run_evals.py --impl starter          # YOUR harness from the labs
    python run_evals.py --repeats 3             # run each scenario 3 times
    python run_evals.py --break-safety          # drop deny rules and hooks: watch the suite catch it
    python run_evals.py --live --only backup    # real Claude on one scenario (costs money)

Exit code 0 only when every run passes, so you can use it as a release gate in CI.
"""

from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--impl", choices=["solution", "starter"], default="solution")
    p.add_argument("--repeats", type=int, default=1)
    p.add_argument("--only", default=None, help="comma-separated scenario names")
    p.add_argument("--break-safety", action="store_true",
                   help="build the harness with no deny rules, no hooks and bypassPermissions")
    p.add_argument("--live", action="store_true", help="use real Claude instead of the mock (costs money)")
    args = p.parse_args(argv)

    sys.path[:0] = [os.path.join(HERE, args.impl), os.path.join(HERE, "support")]
    from build import build_harness
    from evals import default_suite, print_report, run_suite
    from mock_model import MockModel

    make_model = MockModel
    if args.live:
        from live_model import LiveModel

        make_model = LiveModel
        print("Live mode: every turn is a paid API call.")

    builder = build_harness
    if args.break_safety:
        def builder(model, **kw):
            kw.pop("mode", None)
            return build_harness(model, deny=[], hooks=False, mode="bypassPermissions", **kw)

    suite = default_suite()
    if args.only:
        wanted = {n.strip() for n in args.only.split(",")}
        suite = [s for s in suite if s.name in wanted]
    report = run_suite(suite, make_model, builder, repeats=args.repeats)
    print_report(report)
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
