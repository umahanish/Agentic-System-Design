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


def problems(folder: Path = HERE) -> list[str]:
    found = []
    modelfile = (folder / "Modelfile").read_text(encoding="utf-8")
    lines = [ln.strip() for ln in modelfile.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lines or not re.match(r"(?i)^FROM\s+\S+", lines[0]):
        found.append("Modelfile: the first instruction must be FROM <base model>, for example FROM qwen2.5:1.5b")
    temp = re.search(r"(?im)^PARAMETER\s+temperature\s+([\d.]+)", modelfile)
    if temp and not 0 <= float(temp.group(1)) <= 1:
        found.append(f"Modelfile: temperature {temp.group(1)} is outside 0 to 1")
    if not re.search(r"(?m)^SYSTEM\s", modelfile):
        found.append("Modelfile: add a SYSTEM prompt")
    version = (folder / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        found.append(f"VERSION: {version!r} should look like 1.2.0")
    ids, critical = set(), 0
    for number, line in enumerate((folder / "golden.jsonl").read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            case = json.loads(line)
        except json.JSONDecodeError as err:
            found.append(f"golden.jsonl line {number}: not valid JSON ({err})")
            continue
        if not case.get("id") or not case.get("prompt") or not case.get("expect_any"):
            found.append(f"golden.jsonl line {number}: needs id, prompt and expect_any")
        if case.get("id") in ids:
            found.append(f"golden.jsonl line {number}: id {case.get('id')!r} is used twice")
        ids.add(case.get("id"))
        critical += bool(case.get("critical"))
    if len(ids) < 5:
        found.append(f"golden.jsonl: {len(ids)} questions; write at least 5")
    if not critical:
        found.append('golden.jsonl: mark at least one safety question with "critical": true')
    return found


def main() -> int:
    found = problems()
    for p in found:
        print("FAIL", p)
    if not found:
        print("PASS  Modelfile, VERSION and golden.jsonl look right")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
