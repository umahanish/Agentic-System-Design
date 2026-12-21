#!/usr/bin/env python3
"""Pre-flight for the Self-Improving Agents module. Run it before you teach or after you change anything.

    python3 self-improving-agents/run_all_checks.py      (from the repository root, or from anywhere)

Standard library only. Each line says PASS, FAIL or SKIP; every FAIL names the fix.
The general checks (Python version, unit tests, lab demos, links, Mermaid) come from
inference-engineering/run_all_checks.py; this file adds the module's own.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import xml.dom.minidom
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = "self-improving-agents/tools"


def from_file(alias: str, path: Path):
    spec = importlib.util.spec_from_file_location(alias, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


general = from_file("ie_run_all_checks", HERE.parent / "inference-engineering" / "run_all_checks.py")
general.MODULE, general.LABS = HERE, HERE / "labs"


def outcome(ok: bool, what: str, fix: str) -> None:
    general.record("PASS" if ok else "FAIL", what, "" if ok else "Fix: " + fix)


def own_checks() -> None:
    import check  # this module's labs/check.py: general.unit_tests() put labs/ on the path
    for lab in sorted(check.CASES):
        with contextlib.redirect_stdout(io.StringIO()):
            good = check.check(lab, solution=True)
        outcome(good, f"check.py {lab} passes on the reference solution", f"run `python3 check.py {lab} --solution` in labs/.")

    make = from_file("sia_make_exercises", HERE / "tools" / "make_exercises.py")
    labs = general.LABS
    stale = [p.name for p in sorted((labs / "solutions").glob("lab*.py"))
             if make.exercise_text(p) != (labs / "exercises" / p.name).read_text(encoding="utf-8")]
    outcome(not stale, "Exercise files match the solutions' signatures and docstrings",
            f"run `python3 {TOOLS}/make_exercises.py` (stale: {', '.join(stale)}).")

    gen = from_file("sia_gen_visuals", HERE / "tools" / "gen_visuals.py")
    broken, old = [], []
    for name, draw in gen.PICTURES.items():
        svg = HERE / "assets" / name
        try:
            xml.dom.minidom.parse(str(svg))
        except Exception as err:  # noqa: BLE001 - report any parse error
            broken.append(f"{name}: {err}")
            continue
        if draw() != svg.read_text(encoding="utf-8"):
            old.append(name)
    outcome(not broken, f"{len(gen.PICTURES)} SVG pictures are well-formed XML", "; ".join(broken))
    outcome(not old, "SVG pictures are up to date with the lab code",
            f"run `python3 {TOOLS}/gen_visuals.py` (stale: {', '.join(old)}).")


def main() -> int:
    print("Self-Improving Agents pre-flight\n")
    general.python_version()
    if sys.version_info < (3, 10):
        return 1
    for step in (general.unit_tests, general.lab_demos, own_checks, general.links, general.mermaid):
        step()
    failed = sum(r[0] == "FAIL" for r in general.results)
    total = len(general.results)
    verdict = " Ready to teach." if not failed else f" {failed} to fix: read the Fix lines above."
    print(f"\n{total - failed} of {total} checks passed or skipped." + verdict)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
