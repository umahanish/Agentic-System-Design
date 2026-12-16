#!/usr/bin/env python3
"""Pre-flight for the problem-to-production playbook. Run it before you teach or after you change anything.

    python3 problem-to-production/run_all_checks.py      (from the repository root, or from anywhere)

Standard library only; it uses PyYAML and Docker if they are there and skips those checks if not.
Each line says PASS, FAIL or SKIP; every FAIL names the fix. It reuses the general checks (Python
version, unit tests, links, Mermaid) from inference-engineering/run_all_checks.py and adds this
module's own. It never calls a paid API and needs no network.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import re
import shutil
import subprocess
import sys
import tempfile
import time
import xml.dom.minidom
from pathlib import Path

MODULE = Path(__file__).resolve().parent
LABS = MODULE / "labs"
DEPLOY = MODULE / "deploy"
FIX = "Fix: "


def load(name: str, path: Path):
    """Load a module under its own name, so it never clashes with the repository's other tools."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


shared = load("ie_run_all_checks", MODULE.parent / "inference-engineering" / "run_all_checks.py")
shared.MODULE, shared.LABS = MODULE, LABS    # point the shared checks at this module
record = shared.record


def stage_demos() -> None:
    for stage in range(1, 9):
        cmd = f"python3 run_stage.py {stage}"
        started = time.time()
        p = subprocess.run([sys.executable, "run_stage.py", str(stage)], cwd=LABS, capture_output=True,
                           text=True, timeout=180)
        if p.returncode == 0 and p.stdout.strip():
            record("PASS", f"Stage demo `{cmd}` ({time.time() - started:.1f}s)")
        else:
            last = (p.stderr.strip().splitlines() or p.stdout.strip().splitlines() or ["no output"])[-1]
            record("FAIL", f"Stage demo `{cmd}`", f"Fix: run `{cmd}` in labs/ and read the error: {last}")


def reference_solution() -> None:
    import check
    with contextlib.redirect_stdout(io.StringIO()):
        failed = [lab for lab in check.CASES if not check.check(lab, solution=True)]
    record("FAIL" if failed else "PASS", f"check.py passes on the reference solution ({len(check.CASES)} labs)",
           f"Fix: run `python3 check.py {failed[0]} --solution` in labs/." if failed else "")


def exercises_match() -> None:
    make = load("p2p_make_exercises", MODULE / "tools" / "make_exercises.py")
    stale = [src.name for src in sorted((LABS / "solutions").glob("lab*.py"))
             if make.exercise_text(src) != (LABS / "exercises" / src.name).read_text()]
    record("FAIL" if stale else "PASS", "Exercise files match the solutions' signatures and docstrings",
           f"Fix: run `python3 problem-to-production/tools/make_exercises.py` (stale: {', '.join(stale)})."
           if stale else "")


def svg_files() -> None:
    gen = load("p2p_gen_visuals", MODULE / "tools" / "gen_visuals.py")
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
           FIX + "; ".join(broken) if broken else "")
    record("FAIL" if outdated else "PASS", "SVG pictures are up to date with tools/gen_visuals.py",
           f"Fix: run `python3 problem-to-production/tools/gen_visuals.py` (stale: {', '.join(outdated)})."
           if outdated else "")


def journey_pictures() -> None:
    """The visual journey: every picture is there and draws, and the cloud table matches the script."""
    if importlib.util.find_spec("PIL") is None:
        record("SKIP", "Visual journey pictures draw", "Install Pillow to check them (the labs do not need it).")
        return
    gen = load("p2p_gen_journey", MODULE / "tools" / "gen_journey.py")
    images = MODULE / "visual-journey" / "images"
    missing = [name for name in gen.PICTURES if not (images / name).exists()]
    broken = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, draw in gen.PICTURES.items():
            try:
                draw().save(str(Path(tmp) / name))
            except Exception as e:  # noqa: BLE001 - report any drawing error
                broken.append(f"{name}: {e}")
    problems = [f"missing {m}" for m in missing] + broken
    record("FAIL" if problems else "PASS", f"{len(gen.PICTURES)} visual journey pictures exist and draw",
           FIX + "run `python3 problem-to-production/tools/gen_journey.py` (" + "; ".join(problems) + ")."
           if problems else "")
    guide = (MODULE / "visual-journey" / "cloud-guide.md").read_text(encoding="utf-8")
    stale = gen.cloud_table_markdown() not in guide
    record("FAIL" if stale else "PASS", "The cloud table in cloud-guide.md matches tools/gen_journey.py",
           FIX + "run `python3 problem-to-production/tools/gen_journey.py`." if stale else "")


LINK = re.compile(r"\]\(([^)\s]+)\)")


def slug(heading: str) -> str:
    """GitHub's anchor for a heading: lower case, punctuation dropped, spaces to hyphens."""
    text = re.sub(r"[`*_]", "", heading.strip().lower())
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def without_code(md: Path) -> str:
    return re.sub(r"```.*?```", "", md.read_text(encoding="utf-8"), flags=re.S)


def anchors(md: Path) -> set[str]:
    headings = [line.lstrip("#").strip() for line in without_code(md).splitlines() if line.startswith("#")]
    return {slug(h) for h in headings}


def section_links(md: Path):
    """Yield (target, file, anchor) for each link from md to a section of a Markdown file that exists."""
    for target in LINK.findall(without_code(md)):
        if re.match(r"[a-z]+:", target) or "#" not in target:
            continue
        path, anchor = target.split("#", 1)
        file = (md.parent / path) if path else md
        if file.suffix == ".md" and file.exists():
            yield target, file, anchor


def link_anchors() -> None:
    """Links like file.md#section must name a heading that exists. The shared check only checks the file."""
    links = [(md, *link) for md in MODULE.rglob("*.md") for link in section_links(md)]
    broken = [f"{md.relative_to(MODULE)} -> {target}" for md, target, file, anchor in links
              if anchor not in anchors(file)]
    record("FAIL" if broken else "PASS", f"{len(links)} links to a section name a heading that exists",
           FIX + "; ".join(broken[:5]) if broken else "")


def deploy_yaml() -> None:
    try:
        import yaml
    except ImportError:
        record("SKIP", "Compose and Kubernetes files parse as YAML", "Install PyYAML to check them.")
        return
    files = [DEPLOY / "compose" / "compose.yaml", *sorted((DEPLOY / "k8s").glob("*.yaml"))]
    bad = []
    for f in files:
        try:
            docs = [d for d in yaml.safe_load_all(f.read_text(encoding="utf-8")) if d is not None]
            if not docs:
                bad.append(f"{f.name}: empty")
        except yaml.YAMLError as e:
            bad.append(f"{f.name}: {str(e).splitlines()[0]}")
    record("FAIL" if bad else "PASS", f"{len(files)} compose and Kubernetes files parse as YAML",
           FIX + "; ".join(bad) if bad else "")


def compose_config() -> None:
    if not shutil.which("docker"):
        record("SKIP", "docker compose config", "Install Docker to check the compose file.")
        return
    p = subprocess.run(["docker", "compose", "-f", str(DEPLOY / "compose" / "compose.yaml"),
                        "--profile", "vllm-cpu", "--profile", "vllm-gpu", "--profile", "ollama", "config", "-q"],
                       capture_output=True, text=True, timeout=60)
    if p.returncode == 0:
        record("PASS", "docker compose config accepts every profile")
    else:
        last = (p.stderr.strip().splitlines() or ["no output"])[-1]
        record("FAIL", "docker compose config", f"Fix: run `docker compose config` in deploy/compose/: {last}")


def main() -> int:
    print("Problem-to-production playbook pre-flight\n")
    shared.python_version()
    if sys.version_info < (3, 10):
        return 1
    shared.unit_tests()
    stage_demos()
    reference_solution()
    exercises_match()
    svg_files()
    journey_pictures()
    shared.links()
    link_anchors()
    shared.mermaid()
    deploy_yaml()
    compose_config()
    fails = [r for r in shared.results if r[0] == "FAIL"]
    print(f"\n{len(shared.results) - len(fails)} of {len(shared.results)} checks passed or skipped." +
          (" Ready to teach." if not fails else f" {len(fails)} to fix: read the Fix lines above."))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
