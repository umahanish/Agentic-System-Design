"""Stage 5 demo: ROI for an IT service desk copilot, with scenarios and sensitivity.

    python stage5_roi.py                                   # three scenarios + sensitivity
    python stage5_roi.py --set deflection_rate=0.10        # what if self-service is weak?
    python stage5_roi.py --inputs my_inputs.json --months  # your numbers, month by month
    python stage5_roi.py --markdown business-case-numbers.md

No model calls: this stage is about the business, so it runs anywhere.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from bpe.evaluate import markdown_table
from bpe.roi import compute, load_inputs, money, scenario_inputs, sensitivity, summary_table


def parse_set(values: list[str]) -> dict[str, float]:
    out = {}
    for item in values:
        key, _, raw = item.partition("=")
        out[key.strip()] = json.loads(raw)
    return out


def build_report(base: dict, scenario: str) -> str:
    p = scenario_inputs(base, scenario)
    r = compute(p)
    lines = [
        "## Scenarios",
        "",
        markdown_table(summary_table(base)),
        "",
        f"## Sensitivity ({scenario} scenario, each driver moved 25% down and up)",
        "",
        "| Driver | NPV if 25% lower | NPV if 25% higher |",
        "|---|---|---|",
    ]
    for key, low, high in sensitivity(p):
        lines.append(f"| {key} | {money(low)} | {money(high)} |")
    lines += [
        "",
        "## Unit economics",
        "",
        f"- AI usage cost per ticket: ${r.ai_cost_per_ticket:.3f} "
        f"({p['ai_calls_per_ticket']} calls of {p['input_tokens_per_call']:,} input and {p['output_tokens_per_call']:,} output tokens).",
        f"- Labour cost per ticket today: ${p['minutes_per_ticket'] / 60 * p['loaded_hourly_cost']:.2f}.",
        f"- One-time cost: {money(r.one_time)}. Fixed running cost: {money(p['platform_cost_per_month'] + p['run_cost_per_month'])} per month.",
        "",
        "Hours saved are capacity, not cash, until that time is moved to work you would otherwise pay for.",
    ]
    return "\n".join(lines) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inputs", type=Path, help="JSON file with your inputs (default: data/roi_inputs.json)")
    ap.add_argument("--scenario", default="expected")
    ap.add_argument("--set", action="append", default=[], metavar="KEY=VALUE", help="override one input in every scenario")
    ap.add_argument("--months", action="store_true", help="print the month-by-month table")
    ap.add_argument("--markdown", type=Path, help="write the numbers section of the business case")
    args = ap.parse_args()

    base = load_inputs(args.inputs)
    overrides = parse_set(args.set)
    base.update(overrides)
    for adjustments in base.get("scenarios", {}).values():
        adjustments.update(overrides)  # an override applies to every scenario
    text = build_report(base, args.scenario)
    print(text)
    if args.months:
        r = compute(scenario_inputs(base, args.scenario))
        print("| Month | Adoption | Hours saved | Benefit | AI cost | Fixed cost | Net | Cumulative |")
        print("|---|---|---|---|---|---|---|---|")
        for m in r.months:
            print(f"| {m.month} | {m.adoption:.0%} | {m.hours_saved:,.0f} | {money(m.benefit)} | {money(m.ai_cost)} "
                  f"| {money(m.fixed_cost)} | {money(m.net)} | {money(m.cumulative)} |")
    if args.markdown:
        args.markdown.write_text(text)
        print(f"Written to {args.markdown}")


if __name__ == "__main__":
    sys.exit(main())
