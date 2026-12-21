#!/usr/bin/env python3
"""The plan gate for the IaC pipeline (blueprint step 13). Uses the rules from lab 2.

    terraform plan -out=tfplan && terraform show -json tfplan > plan.json
    python3 production-llm-blueprint/tools/plan_gate.py plan.json --environment prod

Exit code 0 when the plan passes, 1 when it is blocked (the pipeline stops), 2 for a bad input file.
Standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys

from _labs import lab


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("plan", help="output of terraform show -json")
    ap.add_argument("--environment", default="dev", choices=["dev", "staging", "prod"])
    ap.add_argument("--mine", action="store_true", help="use your labs/exercises/lab02.py")
    a = ap.parse_args(argv)
    try:
        with open(a.plan, encoding="utf-8") as fh:
            plan = json.load(fh)
    except (OSError, json.JSONDecodeError) as err:
        print(f"Cannot read the plan: {err}")
        return 2
    rules = lab("lab02", a.mine)
    print("Changes:", rules.summary(plan) or "none")
    verdict, found = rules.gate(plan, a.environment)
    for v in found:
        print("  BLOCK", v)
    print(f"Plan gate ({a.environment}): {verdict.upper()}")
    return 0 if verdict == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
