#!/usr/bin/env python3
"""Pre-flight for the interview preparation part. Run it before you teach or after you change a question.

    python3 interview-prep/run_all_checks.py      (from the repository root, or from anywhere)

Standard library only. Each line says PASS, FAIL or SKIP; every FAIL names the fix.
It reuses the general checks (Python version, unit tests, links, Mermaid) from
inference-engineering/run_all_checks.py and adds this part's own.
"""

from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
import xml.dom.minidom
from pathlib import Path

MODULE = Path(__file__).resolve().parent
TOOLS = MODULE / "tools"
LINK = re.compile(r"\]\(([^)\s]+)\)")


def load(name: str, path: Path):
    """Load a module under its own name, so it never clashes with the repository's other tools."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


shared = load("ie_run_all_checks", MODULE.parent / "inference-engineering" / "run_all_checks.py")
shared.MODULE, shared.LABS = MODULE, MODULE    # unit tests live in interview-prep/tests
record = shared.record
questions = load("ip_questions", TOOLS / "questions.py")

MOCKS = [("architect", "core", "60"), ("architect", "senior", "60"), ("fde", "core", "45"), ("fde", "senior", "60")]


def banks() -> None:
    qs = questions.load()
    found = questions.problems(qs)
    record("FAIL" if found else "PASS", f"{len(qs)} questions have every part (scenario, answer, table, follow-ups)",
           "Fix: " + "; ".join(found[:5]) if found else "")
    stale = questions.INDEX.read_text(encoding="utf-8") != questions.index_markdown(qs)
    record("FAIL" if stale else "PASS", "question-index.md is up to date with the banks",
           "Fix: run `python3 interview-prep/tools/questions.py index`." if stale else "")


def mock_demos() -> None:
    for role, level, minutes in MOCKS:
        cmd = f"questions.py mock --role {role} --level {level} --minutes {minutes}"
        p = subprocess.run([sys.executable, str(TOOLS / "questions.py"), "mock", "--role", role, "--level", level,
                            "--minutes", minutes], capture_output=True, text=True, timeout=60)
        ok = p.returncode == 0 and "follow-up:" in p.stdout
        record("PASS" if ok else "FAIL", f"Mock picker `{cmd}`",
               "" if ok else f"Fix: run `python3 interview-prep/tools/{cmd}` and read the error.")


def svg_files() -> None:
    gen = load("ip_gen_visuals", TOOLS / "gen_visuals.py")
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
    record("FAIL" if outdated else "PASS", "SVG pictures are up to date with the banks",
           f"Fix: run `python3 interview-prep/tools/gen_visuals.py` (stale: {', '.join(outdated)})." if outdated else "")


def slug(heading: str) -> str:
    """GitHub's anchor for a heading: lower case, punctuation dropped, spaces to hyphens."""
    text = re.sub(r"[`*_]", "", heading.strip().lower())
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def without_code(md: Path) -> str:
    return re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)


def anchors(md: Path) -> set[str]:
    return {slug(line.lstrip("#")) for line in without_code(md).splitlines() if line.startswith("#")}


def link_anchors() -> None:
    """Links like file.md#section must name a heading that exists. The shared check only checks the file."""
    links, broken = 0, []
    for md in MODULE.rglob("*.md"):
        for target in LINK.findall(without_code(md)):
            if re.match(r"[a-z]+:", target) or "#" not in target:
                continue
            path, anchor = target.split("#", 1)
            file = (md.parent / path) if path else md
            if file.suffix == ".md" and file.exists():
                links += 1
                if anchor not in anchors(file):
                    broken.append(f"{md.relative_to(MODULE)} -> {target}")
    record("FAIL" if broken else "PASS", f"{links} links to a section name a heading that exists",
           "Fix: correct the anchor or the heading: " + "; ".join(broken[:5]) if broken else "")


def main() -> int:
    print("Interview preparation pre-flight\n")
    shared.python_version()
    if sys.version_info < (3, 10):
        return 1
    shared.unit_tests()
    banks()
    mock_demos()
    svg_files()
    shared.links()
    link_anchors()
    shared.mermaid()
    fails = [r for r in shared.results if r[0] == "FAIL"]
    print(f"\n{len(shared.results) - len(fails)} of {len(shared.results)} checks passed or skipped." +
          (" Ready to teach." if not fails else f" {len(fails)} to fix: read the Fix lines above."))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
