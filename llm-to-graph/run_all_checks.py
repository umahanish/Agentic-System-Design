#!/usr/bin/env python3
"""Pre-flight for the LLM-to-graph lesson. Run it before you teach or after you change anything.

    python3 llm-to-graph/run_all_checks.py      (from the repository root, or from anywhere)

Standard library only. Each line says PASS, FAIL or SKIP; every FAIL names the fix.
Optional: set MERMAID_CHECK to a command that takes Markdown files and validates their
Mermaid blocks (for example `node /path/to/parse.mjs`) to check diagrams too.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import re
import shlex
import subprocess
import sys
import time
import unittest
import xml.dom.minidom
from pathlib import Path

MODULE = Path(__file__).resolve().parent
LABS = MODULE / "labs"
results: list[tuple[str, str, str]] = []


def record(status: str, name: str, detail: str = "") -> None:
    results.append((status, name, detail))
    print(f"{status:<5} {name}" + (f"\n      {detail}" if detail else ""))


def load(name: str, path: Path):
    """Load a module under its own name, so it never clashes with the repository's other tools."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def python_version() -> None:
    ok = sys.version_info >= (3, 10)
    record("PASS" if ok else "FAIL", f"Python {sys.version.split()[0]}",
           "" if ok else "Fix: install Python 3.10 or newer.")


def unit_tests() -> None:
    sys.path.insert(0, str(LABS))
    os.chdir(LABS)
    suite = unittest.defaultTestLoader.discover(str(LABS / "tests"))
    buf = io.StringIO()
    res = unittest.TextTestRunner(stream=buf, verbosity=0).run(suite)
    ok = res.wasSuccessful()
    record("PASS" if ok else "FAIL", f"Unit tests ({res.testsRun} tests)",
           "" if ok else "Fix: run `python3 -m unittest discover -s tests -v` in labs/ and read the first failure.")


DEMOS = [
    ["--step", "1"], ["--step", "2"], ["--step", "3"], ["--step", "4", "--ticket", "T06"], ["--step", "5"],
    ["--step", "5", "--bar", "0.9", "--teach-graph-software"], ["--step", "1", "--better-model"],
]


def lab_demos() -> None:
    for args in DEMOS:
        t0 = time.time()
        p = subprocess.run([sys.executable, "lab_ladder.py", *args], cwd=LABS, capture_output=True, text=True,
                           timeout=120)
        took = time.time() - t0
        ok = p.returncode == 0 and p.stdout.strip() != ""
        cmd = "python3 lab_ladder.py " + " ".join(args)
        detail = "" if ok else f"Fix: run `{cmd}` in labs/ and read the error: " \
                               f"{(p.stderr.strip().splitlines() or ['no output'])[-1]}"
        record("PASS" if ok else "FAIL", f"Lab demo `{cmd}` ({took:.1f}s)", detail)


def checks_against_solutions() -> None:
    import check
    for lab in check.CASES:
        with contextlib.redirect_stdout(io.StringIO()):
            failed = check.check(lab, "solutions")
        record("PASS" if not failed else "FAIL", f"check.py {lab} passes on the reference solution",
               "" if not failed else "Fix: run `python3 check.py --solution` in labs/.")


def exercises_in_sync() -> None:
    make = load("ltg_make_exercises", MODULE / "tools" / "make_exercises.py")
    stale = []
    for src in sorted((LABS / "solutions").glob("lab*.py")):
        text = src.read_text().replace('"""Lab', '"""Exercise for lab', 1)
        if make.strip(text) != (LABS / "exercises" / src.name).read_text():
            stale.append(src.name)
    record("PASS" if not stale else "FAIL", "Exercise files match the solutions' signatures and docstrings",
           "" if not stale else f"Fix: run `python3 llm-to-graph/tools/make_exercises.py` (stale: {', '.join(stale)}).")


def pictures() -> None:
    gen = load("ltg_gen_visuals", MODULE / "tools" / "gen_visuals.py")
    bad, stale = [], []
    for name, fn in gen.PICTURES.items():
        path = MODULE / "assets" / name
        try:
            xml.dom.minidom.parse(str(path))
        except Exception as e:  # noqa: BLE001
            bad.append(f"{name}: {e}")
            continue
        if fn() != path.read_text(encoding="utf-8"):
            stale.append(name)
    record("PASS" if not bad else "FAIL", f"{len(gen.PICTURES)} SVG pictures are well-formed XML",
           "" if not bad else "Fix: " + "; ".join(bad))
    record("PASS" if not stale else "FAIL", "SVG pictures are up to date with the lab code",
           "" if not stale else f"Fix: run `python3 llm-to-graph/tools/gen_visuals.py` (stale: {', '.join(stale)}).")


LINK = re.compile(r"\]\(([^)\s]+)\)")


def links() -> None:
    broken = []
    files = list(MODULE.rglob("*.md"))
    for md in files:
        text = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)
        for target in LINK.findall(text):
            if re.match(r"[a-z]+:", target) or target.startswith("#"):
                continue
            path = target.split("#", 1)[0]
            if path and not (md.parent / path).exists():
                broken.append(f"{md.relative_to(MODULE)} -> {target}")
    record("PASS" if not broken else "FAIL", f"Relative links in {len(files)} Markdown files resolve",
           "" if not broken else "Fix: " + "; ".join(broken[:5]))


def mermaid() -> None:
    cmd = os.environ.get("MERMAID_CHECK")
    files = [str(p) for p in MODULE.rglob("*.md") if "```mermaid" in p.read_text(encoding="utf-8")]
    if not cmd:
        record("SKIP", f"Mermaid syntax ({len(files)} files with diagrams)",
               "Set MERMAID_CHECK to a Mermaid validator command to check them; GitHub renders them either way.")
        return
    p = subprocess.run(shlex.split(cmd) + files, capture_output=True, text=True)
    record("PASS" if p.returncode == 0 else "FAIL", f"Mermaid syntax: {p.stdout.strip().splitlines()[-1:] or ''}",
           "" if p.returncode == 0 else "Fix: " + p.stdout.strip()[-300:])


def main() -> int:
    print("LLM-to-graph lesson pre-flight\n")
    python_version()
    if sys.version_info < (3, 10):
        return 1
    unit_tests()
    lab_demos()
    checks_against_solutions()
    exercises_in_sync()
    pictures()
    links()
    mermaid()
    fails = [r for r in results if r[0] == "FAIL"]
    print(f"\n{len(results) - len(fails)} of {len(results)} checks passed or skipped." +
          (" Ready to teach." if not fails else f" {len(fails)} to fix: read the Fix lines above."))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
