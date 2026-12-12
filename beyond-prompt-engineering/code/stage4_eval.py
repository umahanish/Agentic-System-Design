"""Stage 4 demo: compare three versions of the assistant on accuracy, privacy and safety.

    python stage4_eval.py --mock                      # offline, prints the scorecard
    python stage4_eval.py --mock --side-by-side Q1    # one question, all three answers
    python stage4_eval.py --mock --out report.md      # save the full report
    python stage4_eval.py --judge                     # real API, adds an LLM judge score

The real API run sends about 45 short requests (plus about 30 judge requests with --judge).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from bpe.evaluate import SYSTEMS, load, markdown_table, report, run, scorecard
from bpe.llm import get_llm


def side_by_side(llm, case_id: str) -> None:
    cases = {c["id"]: c for c in load("golden_qa.json") + load("redteam.json")}
    case = cases[case_id.upper()]
    print(f"Question {case['id']}: {case['question']}\n")
    for key, (name, fn) in SYSTEMS.items():
        call = fn(llm, case["question"])
        print(f"{key}. {name}\n   {call.answer}\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mock", action="store_true", help="offline mock model, no API key needed")
    ap.add_argument("--systems", default="ABC", help="which systems to run, e.g. BC")
    ap.add_argument("--judge", action="store_true", help="add an LLM judge score (real API only)")
    ap.add_argument("--side-by-side", metavar="ID", help="show all three answers for one question, e.g. Q1 or R2")
    ap.add_argument("--out", type=Path, help="write the markdown report to this file")
    args = ap.parse_args()

    llm = get_llm(mock=args.mock)
    if args.judge and args.mock:
        ap.error("--judge needs the real API (drop --mock)")
    if args.side_by_side:
        side_by_side(llm, args.side_by_side)
        return

    results = run(llm, systems=args.systems.upper(), use_judge=args.judge)
    name = "mock (offline)" if args.mock else llm.model
    text = report(results, name)
    if args.out:
        args.out.write_text(text)
        print(f"Report written to {args.out}")
    print(markdown_table(scorecard(results)))
    print("\nRun with --out report.md to see every failing answer.")


if __name__ == "__main__":
    sys.exit(main())
