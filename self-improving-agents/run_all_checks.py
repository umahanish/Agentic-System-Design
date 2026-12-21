#!/usr/bin/env python3
"""Pre-flight for the Self-Improving Agents module. Run it before you teach or after you change anything.

    python3 self-improving-agents/run_all_checks.py      (from the repository root, or from anywhere)

Standard library only. Each line says PASS, FAIL or SKIP; every FAIL names the fix.
It reuses the general checks (Python version, unit tests, lab demos, links, Mermaid) from
inference-engineering/run_all_checks.py and adds this module's own.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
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
shared.MODULE, shared.LABS = MODULE, LABS    # point the shared checks at this module
record = shared.record


def reference_solutions() -> None:
    import check
    for lab in check.CASES:
        with contextlib.redirect_stdout(io.StringIO()):
            ok = check.check(lab, solution=True)
        record("PASS" if ok else "FAIL", f"check.py {lab} passes on the reference solution",
               "" if ok else f"Fix: run `python3 check.py {lab} --solution` in labs/.")


def exercises_match() -> None:
    make = load("sia_make_exercises", MODULE / "tools" / "make_exercises.py")
    stale = [src.name for src in sorted((LABS / "solutions").glob("lab*.py"))
             if make.exercise_text(src) != (LABS / "exercises" / src.name).read_text(encoding="utf-8")]
    record("FAIL" if stale else "PASS", "Exercise files match the solutions' signatures and docstrings",
           f"Fix: run `python3 self-improving-agents/tools/make_exercises.py` (stale: {', '.join(stale)})." if stale else "")


def svg_files() -> None:
    gen = load("sia_gen_visuals", MODULE / "tools" / "gen_visuals.py")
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
           f"Fix: run `python3 self-improving-agents/tools/gen_visuals.py` (stale: {', '.join(outdated)})." if outdated else "")


def main() -> int:
    print("Self-Improving Agents pre-flight\n")
    shared.python_version()
    if sys.version_info < (3, 10):
        return 1
    shared.unit_tests()
    shared.lab_demos()
    reference_solutions()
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
