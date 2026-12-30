#!/usr/bin/env python3
"""Pre-flight for the local MCP hub. Run it before you teach or after you change anything.

    python local-mcp-hub/run_all_checks.py      (from the repository root, or from anywhere)

Standard library only; works on Windows, Linux and macOS. Each line says PASS, FAIL or SKIP.
  1. every Python file compiles
  2. the end-to-end tests (start the real hub on free ports and call it)
  3. sample configs parse: JSON client configs, WinSW XML, systemd units (if systemd-analyze exists)
  4. relative links in the markdown files
"""
from __future__ import annotations

import json
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
import xml.dom.minidom
from pathlib import Path

MODULE = Path(__file__).resolve().parent
results: list[str] = []


def record(status: str, name: str, detail: str = "") -> None:
    results.append(status)
    print(f"{status:4} {name}" + (f"  ({detail})" if detail else ""), flush=True)


def compile_all() -> None:
    bad = []
    files = [p for p in MODULE.rglob("*.py") if ".hub" not in p.relative_to(MODULE).parts]
    for path in files:
        try:
            py_compile.compile(str(path), doraise=True, cfile=str(Path(tempfile.gettempdir()) / "mcphub-check.pyc"))
        except py_compile.PyCompileError as exc:
            bad.append(f"{path.relative_to(MODULE)}: {exc.msg}")
    record("FAIL" if bad else "PASS", "Python files compile", "; ".join(bad[:3]) or f"{len(files)} files")


def unit_tests() -> None:
    if sys.version_info < (3, 11):
        record("FAIL", "End-to-end tests", "needs Python 3.11 or newer")
        return
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=MODULE,
                          capture_output=True, text=True, timeout=600, encoding="utf-8", errors="replace")
    tail = (proc.stdout + proc.stderr).strip().splitlines()
    summary = " ".join(line for line in tail if line.startswith(("Ran ", "OK", "FAILED")))
    record("PASS" if proc.returncode == 0 else "FAIL", "End-to-end tests",
           summary if proc.returncode == 0 else " | ".join(tail[-12:]))


def sample_configs() -> None:
    problems = []
    for path in sorted((MODULE / "clients").glob("*.json")):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            problems.append(f"{path.name}: {exc}")
    for path in sorted((MODULE / "windows" / "winsw").glob("*.xml")):
        try:
            xml.dom.minidom.parse(str(path))
        except Exception as exc:
            problems.append(f"{path.name}: {exc}")
    record("FAIL" if problems else "PASS", "Client JSON and WinSW XML parse", "; ".join(problems) or "ok")
    tool = shutil.which("systemd-analyze")
    units = sorted((MODULE / "linux" / "systemd").glob("*.service")) + sorted((MODULE / "linux" / "systemd").glob("*.target"))
    if not tool:
        record("SKIP", "systemd units verify", "systemd-analyze not found (fine on Windows)")
        return
    with tempfile.TemporaryDirectory() as tmp:
        names = []
        for unit in units:
            name = unit.name.replace("@.service", "@sast.service")
            (Path(tmp) / name).write_text(unit.read_text(encoding="utf-8"), encoding="utf-8")
            names.append(f"./{name}")
        proc = subprocess.run([tool, "verify", "--man=no", *names], cwd=tmp, capture_output=True, text=True)
    record("PASS" if proc.returncode == 0 else "FAIL", "systemd units verify",
           (proc.stdout + proc.stderr).strip()[:300] or f"{len(names)} units")


def links() -> None:
    broken = []
    files = sorted(p for p in MODULE.rglob("*.md") if not {".hub", "kb"} & set(p.relative_to(MODULE).parts))
    for md in files:
        text = re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)
        for target in re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", text):
            if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                continue
            path = urllib.parse.unquote(target.split("#", 1)[0])
            if path and not (md.parent / path).exists():
                broken.append(f"{md.relative_to(MODULE)} -> {target}")
    record("FAIL" if broken else "PASS", "Relative links", "; ".join(broken[:5]) or f"{len(files)} files")


def main() -> int:
    print(f"Local MCP hub checks, Python {sys.version.split()[0]}\n")
    compile_all()
    unit_tests()
    sample_configs()
    links()
    failed = results.count("FAIL")
    print(f"\n{results.count('PASS')} passed, {failed} failed, {results.count('SKIP')} skipped")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
