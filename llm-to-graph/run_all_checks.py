#!/usr/bin/env python3
"""Pre-flight for the LLM-to-graph lesson. Run it before you teach or after you change anything.

    python3 llm-to-graph/run_all_checks.py      (from the repository root, or from anywhere)

Standard library only. Each line says PASS, FAIL or SKIP; every FAIL names the fix.
It reuses the general checks (Python version, unit tests, links, Mermaid) from
inference-engineering/run_all_checks.py and adds this lesson's own.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import subprocess
import sys
import time
import xml.dom.minidom
from pathlib import Path

MODULE = Path(__file__).resolve().parent
LABS = MODULE / "labs"


def load(name: str, path: Path):
    """Load a module under its own name, so it never clashes with the repository's other tools."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


shared = load("ie_run_all_checks", MODULE.parent / "inference-engineering" / "run_all_checks.py")
shared.MODULE, shared.LABS = MODULE, LABS    # point the shared checks at this lesson
record = shared.record

DEMOS = [
    ["--step", "1"], ["--step", "2"], ["--step", "3"], ["--step", "4", "--ticket", "T06"], ["--step", "5"],
    ["--step", "5", "--bar", "0.9", "--teach-graph-software"], ["--step", "1", "--better-model"],
]


def lab_demos() -> None:
    for args in DEMOS:
        cmd = "python3 lab_ladder.py " + " ".join(args)
        started = time.time()
        p = subprocess.run([sys.executable, "lab_ladder.py", *args], cwd=LABS, capture_output=True, text=True,
                           timeout=120)
        if p.returncode == 0 and p.stdout.strip():
            record("PASS", f"Lab demo `{cmd}` ({time.time() - started:.1f}s)")
        else:
            last = (p.stderr.strip().splitlines() or ["no output"])[-1]
            record("FAIL", f"Lab demo `{cmd}`", f"Fix: run `{cmd}` in labs/ and read the error: {last}")


def reference_solution() -> None:
    import check
    with contextlib.redirect_stdout(io.StringIO()):
        failed = sum(check.check(lab, "solutions") for lab in check.CASES)
    record("FAIL" if failed else "PASS", "check.py passes on the reference solution",
           "Fix: run `python3 check.py --solution` in labs/." if failed else "")


def exercises_match() -> None:
    make = load("ltg_make_exercises", MODULE / "tools" / "make_exercises.py")
    stale = [src.name for src in sorted((LABS / "solutions").glob("lab*.py"))
             if make.exercise_text(src) != (LABS / "exercises" / src.name).read_text()]
    record("FAIL" if stale else "PASS", "Exercise files match the solutions' signatures and docstrings",
           f"Fix: run `python3 llm-to-graph/tools/make_exercises.py` (stale: {', '.join(stale)})." if stale else "")


def svg_files() -> None:
    gen = load("ltg_gen_visuals", MODULE / "tools" / "gen_visuals.py")
    broken, outdated = [], []
    for name, draw in gen.PICTURES.items():
        file = MODULE / "assets" / name
        try:
            xml.dom.minidom.parse(str(file))
        except Exception as e:  # noqa: BLE001 - report any parse error
            broken.append(f"{name}: {e}")
        else:
            if draw() != file.read_text(encoding="utf-8"):
                outdated.append(name)
    record("FAIL" if broken else "PASS", f"{len(gen.PICTURES)} SVG pictures are well-formed XML",
           "Fix: " + "; ".join(broken) if broken else "")
    record("FAIL" if outdated else "PASS", "SVG pictures are up to date with the lab code",
           f"Fix: run `python3 llm-to-graph/tools/gen_visuals.py` (stale: {', '.join(outdated)})." if outdated else "")


def main() -> int:
    print("LLM-to-graph lesson pre-flight\n")
    shared.python_version()
    if sys.version_info < (3, 10):
        return 1
    shared.unit_tests()
    lab_demos()
    reference_solution()
    exercises_match()
    svg_files()
    shared.links()
    shared.mermaid()
    fails = [r for r in shared.results if r[0] == "FAIL"]
    print(f"\n{len(shared.results) - len(fails)} of {len(shared.results)} checks passed or skipped." +
          (" Ready to teach." if not fails else f" {len(fails)} to fix: read the Fix lines above."))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
