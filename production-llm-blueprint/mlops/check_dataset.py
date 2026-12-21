#!/usr/bin/env python3
"""Check a fine-tuning dataset before any training job runs (blueprint step 11).

    python3 check_dataset.py sample-data/train.jsonl --eval ../evals/datasets/golden.jsonl

Fails (exit 1) on: a line that is not JSON or not in chat format, an empty message, an exact duplicate,
a card number anywhere (Luhn check from lab 5), and any eval prompt that also appears in the training
data (leakage: the model would be graded on questions it has memorised). Standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from _labs import lab  # noqa: E402

ROLES = {"system", "user", "assistant"}


def problems(train_lines: list[str], eval_prompts: set[str], guard) -> list[str]:
    found, seen = [], set()
    for n, line in enumerate(train_lines, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            messages = row["messages"]
        except (json.JSONDecodeError, KeyError, TypeError):
            found.append(f"line {n}: not JSON in the form {{\"messages\": [...]}}")
            continue
        if not messages or messages[-1].get("role") != "assistant":
            found.append(f"line {n}: the last message must be the assistant's answer")
        for m in messages:
            text = str(m.get("content", ""))
            if m.get("role") not in ROLES or not text.strip():
                found.append(f"line {n}: every message needs a role ({', '.join(sorted(ROLES))}) and text")
            if guard.redact_cards(text) != text:
                found.append(f"line {n}: contains a card number: remove or mask it before training")
            if m.get("role") == "user" and text.strip().lower() in eval_prompts:
                found.append(f"line {n}: this prompt is in the eval set (leakage): remove it from one of them")
        key = json.dumps(messages, sort_keys=True)
        if key in seen:
            found.append(f"line {n}: exact duplicate of an earlier example")
        seen.add(key)
    return found


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("train")
    ap.add_argument("--eval", action="append", default=[], help="eval dataset(s) to check for leakage")
    a = ap.parse_args(argv)
    prompts = set()
    for path in a.eval:
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                prompts.add(json.loads(line)["prompt"].strip().lower())
    lines = Path(a.train).read_text(encoding="utf-8").splitlines()
    found = problems(lines, prompts, lab("lab05"))
    for p in found:
        print("  FAIL", p)
    print(f"{len([x for x in lines if x.strip()])} examples, {len(found)} problems")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
