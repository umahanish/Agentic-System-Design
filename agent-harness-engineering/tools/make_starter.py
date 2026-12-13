#!/usr/bin/env python3
"""Generate code/starter/ from code/solution/ by cutting out the lab regions.

In the solution, every piece a student writes is marked:

    # >>> LAB 3: One line saying what to do.
    # | Optional hint lines, kept in the starter.
    ...reference code...
    # <<< LAB 3

The starter keeps the marker and hint lines as comments and replaces the code
with  raise NotImplementedError("Lab 3: One line saying what to do.")

    python tools/make_starter.py          # write code/starter/
    python tools/make_starter.py --check  # exit 1 if code/starter/ is out of date (used by run_all_checks.py)

Run it from the module folder or the repository root. Edit the solution, never
the starter, then run this script.
"""

from __future__ import annotations

import os
import re
import sys

MODULE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOLUTION = os.path.join(MODULE, "code", "solution")
STARTER = os.path.join(MODULE, "code", "starter")
OPEN = re.compile(r"^(\s*)# >>> LAB (\d+): (.*)$")
CLOSE = re.compile(r"^\s*# <<< LAB (\d+)\s*$")
HEADER = ("# STARTER FILE, generated from code/solution/ by tools/make_starter.py.\n"
          "# Fill in the parts marked LAB n TODO. Check your work with: python check.py <n>\n")


def strip(source: str, filename: str) -> str:
    out, lines, i = [], source.splitlines(), 0
    while i < len(lines):
        m = OPEN.match(lines[i])
        if not m:
            out.append(lines[i])
            i += 1
            continue
        indent, lab, what = m.groups()
        out.append(f"{indent}# LAB {lab} TODO: {what}")
        i += 1
        while i < len(lines) and lines[i].strip().startswith("# |"):
            out.append(lines[i])
            i += 1
        start = i
        while i < len(lines) and not CLOSE.match(lines[i]):
            i += 1
        if i == len(lines):
            raise SystemExit(f"{filename}: LAB {lab} region starting near line {start} is never closed")
        if CLOSE.match(lines[i]).group(1) != lab:
            raise SystemExit(f"{filename}: LAB {lab} region closed with a different lab number")
        message = f"Lab {lab}: {what}".replace("\\", "\\\\").replace('"', '\\"')
        out.append(f'{indent}raise NotImplementedError("{message}")')
        i += 1  # skip the closing marker
    return HEADER + "\n".join(out) + "\n"


def build() -> dict:
    files = {}
    for name in sorted(os.listdir(SOLUTION)):
        if name.endswith(".py"):
            with open(os.path.join(SOLUTION, name)) as f:
                files[name] = strip(f.read(), name)
    return files


def main(argv) -> int:
    files = build()
    if "--check" in argv:
        stale = []
        for name, text in files.items():
            path = os.path.join(STARTER, name)
            if not os.path.exists(path) or open(path).read() != text:
                stale.append(name)
        extra = sorted(set(n for n in os.listdir(STARTER) if n.endswith(".py")) - set(files)) \
            if os.path.isdir(STARTER) else []
        if stale or extra:
            print(f"starter/ is out of date: {stale + extra}. Run: python tools/make_starter.py")
            return 1
        print(f"starter/ matches solution/ ({len(files)} files).")
        return 0
    os.makedirs(STARTER, exist_ok=True)
    for name, text in files.items():
        with open(os.path.join(STARTER, name), "w") as f:
            f.write(text)
    todo = sum(t.count("raise NotImplementedError") for t in files.values())
    print(f"Wrote {len(files)} files to code/starter/ with {todo} TODO regions.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
