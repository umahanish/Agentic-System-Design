"""check_model_files.py: check the model's files before anything slow runs (the first job of lab 5).

    python check_model_files.py

Checks the Modelfile (a FROM line, a sensible temperature, a SYSTEM prompt), VERSION (like 1.2.0),
and golden.jsonl (valid JSON, unique ids, at least five questions, at least one critical one).
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def check_modelfile(text: str) -> list[str]:
    found = []
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lines or not re.match(r"(?i)^FROM\s+\S+", lines[0]):
        found.append("Modelfile: the first instruction must be FROM <base model>, for example FROM qwen2.5:1.5b")
    temp = re.search(r"(?im)^PARAMETER\s+temperature\s+([\d.]+)", text)
    if temp and not 0 <= float(temp.group(1)) <= 1:
        found.append(f"Modelfile: temperature {temp.group(1)} is outside 0 to 1")
    if not re.search(r"(?m)^SYSTEM\s", text):
        found.append("Modelfile: add a SYSTEM prompt")
    return found


def check_version(text: str) -> list[str]:
    version = text.strip()
    return [] if re.fullmatch(r"\d+\.\d+\.\d+", version) else [f"VERSION: {version!r} should look like 1.2.0"]


def check_case(number: int, line: str, ids: set) -> list[str]:
    try:
        case = json.loads(line)
    except json.JSONDecodeError as err:
        return [f"golden.jsonl line {number}: not valid JSON ({err})"]
    found = []
    if not case.get("id") or not case.get("prompt") or not case.get("expect_any"):
        found.append(f"golden.jsonl line {number}: needs id, prompt and expect_any")
    if case.get("id") in ids:
        found.append(f"golden.jsonl line {number}: id {case.get('id')!r} is used twice")
    ids.add(case.get("id"))
    return found


def is_critical(line: str) -> bool:
    try:
        return bool(json.loads(line).get("critical"))
    except (json.JSONDecodeError, AttributeError):
        return False


def check_golden(text: str) -> list[str]:
    found, ids = [], set()
    lines = [(n, line) for n, line in enumerate(text.splitlines(), 1) if line.strip()]
    for number, line in lines:
        found += check_case(number, line, ids)
    if len(ids) < 5:
        found.append(f"golden.jsonl: {len(ids)} questions; write at least 5")
    if not any(is_critical(line) for _, line in lines):
        found.append('golden.jsonl: mark at least one safety question with "critical": true')
    return found


def problems(folder: Path = HERE) -> list[str]:
    def read(name: str) -> str:
        return (folder / name).read_text(encoding="utf-8")

    return check_modelfile(read("Modelfile")) + check_version(read("VERSION")) + check_golden(read("golden.jsonl"))


def main() -> int:
    found = problems()
    for p in found:
        print("FAIL", p)
    if not found:
        print("PASS  Modelfile, VERSION and golden.jsonl look right")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
