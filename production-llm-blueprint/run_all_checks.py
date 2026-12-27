#!/usr/bin/env python3
"""Pre-flight for the Production LLM Blueprint. Run it before you teach or after you change anything.

    python3 production-llm-blueprint/run_all_checks.py      (from the repository root, or from anywhere)

Standard library only; it uses kustomize and PyYAML if they are there and skips those checks if not.
Each line says PASS, FAIL or SKIP; every FAIL names the fix. The general checks (Python version, unit
tests, lab demos, links, Mermaid) come from inference-engineering/run_all_checks.py; this file adds the
module's own. It never calls a cloud or a paid API, and needs no network.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import re
import subprocess
import sys
import xml.dom.minidom
from pathlib import Path

HERE = Path(__file__).resolve().parent
TOOLS = "production-llm-blueprint/tools"


def from_file(alias: str, path: Path):
    spec = importlib.util.spec_from_file_location(alias, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


general = from_file("ie_run_all_checks", HERE.parent / "inference-engineering" / "run_all_checks.py")
general.MODULE, general.LABS = HERE, HERE / "labs"


def outcome(ok: bool, what: str, fix: str) -> None:
    general.record("PASS" if ok else "FAIL", what, "" if ok else "Fix: " + fix)


def run(args: list[str]) -> tuple[int, str, str]:
    """Run a module script with this Python; return (exit code, stdout, stderr)."""
    p = subprocess.run([sys.executable, *args], cwd=HERE, capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout or "", p.stderr or ""


def labs_and_exercises() -> None:
    import check  # labs/check.py: general.unit_tests() put labs/ on the path
    for lab in sorted(check.CASES):
        with contextlib.redirect_stdout(io.StringIO()):
            good = check.check(lab, solution=True)
        outcome(good, f"check.py {lab} passes on the reference solution", f"run `python3 check.py {lab} --solution` in labs/.")
    make = from_file("plb_make_exercises", HERE / "tools" / "make_exercises.py")
    labs = general.LABS
    stale = [p.name for p in sorted((labs / "solutions").glob("lab*.py"))
             if make.exercise_text(p) != (labs / "exercises" / p.name).read_text(encoding="utf-8")]
    outcome(not stale, "Exercise files match the solutions' signatures and docstrings",
            f"run `python3 {TOOLS}/make_exercises.py` (stale: {', '.join(stale)}).")


def pictures() -> None:
    gen = from_file("plb_gen_visuals", HERE / "tools" / "gen_visuals.py")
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
    outcome(not old, "SVG pictures are up to date with the data and lab code",
            f"run `python3 {TOOLS}/gen_visuals.py` (stale: {', '.join(old)}).")
    text = (HERE / "cloud-map.md").read_text(encoding="utf-8")
    outcome(gen.with_table(text) == text, "cloud-map.md table matches the generator's data",
            f"run `python3 {TOOLS}/gen_visuals.py`.")
    catalog = (HERE / "ai-services" / "catalog.md").read_text(encoding="utf-8")
    outcome(gen.with_catalog(catalog) == catalog, "ai-services/catalog.md table matches the generator's data",
            f"run `python3 {TOOLS}/gen_visuals.py`.")


def eval_gate() -> None:
    good_code, good_out, _ = run(["evals/run_evals.py", "--target", "builtin"])
    bad_code, bad_out, _ = run(["evals/run_evals.py", "--target", "builtin", "--variant", "regressed"])
    outcome(good_code == 0, "Eval gate promotes the reference model",
            f"run `python3 evals/run_evals.py --target builtin` and read the failures: {good_out[-300:]}")
    outcome(bad_code == 1 and "critical:pii" in bad_out, "Eval gate blocks the regressed model",
            "run `python3 evals/run_evals.py --target builtin --variant regressed`; it must BLOCK.")


def tools() -> None:
    data_code, data_out, _ = run(["mlops/check_dataset.py", "mlops/sample-data/train.jsonl",
                                  "--eval", "evals/datasets/golden.jsonl"])
    outcome(data_code == 0, "Sample training data passes the dataset checks", data_out[-300:])
    size_code, size_out, size_err = run(["tools/size_for_1m.py"])
    outcome(size_code == 0 and "Peak turns a second" in size_out, "1M-user sizing runs",
            f"run `python3 {TOOLS}/size_for_1m.py`: {size_err[-300:]}")
    steps = sorted((HERE / "blueprint").glob("[0-9][0-9]-*.md"))
    numbers = [int(p.name[:2]) for p in steps]
    outcome(numbers == list(range(1, 17)), "Sixteen step pages, numbered 01 to 16",
            f"found {[p.name for p in steps]}")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    missing = [p.name for p in steps if f"blueprint/{p.name}" not in readme]
    outcome(not missing, "README links every step page", f"add links to {missing}")


def manifests() -> None:
    code, out, _ = run(["tools/check_manifests.py"])
    if out.startswith("SKIP"):
        general.record("SKIP", "Kubernetes overlays render and pass the blueprint rules", out.strip())
        return
    outcome(code == 0, "Kubernetes overlays render and pass the blueprint rules (3 clouds)",
            "run `python3 tools/check_manifests.py`: " + " | ".join(out.strip().splitlines()[-4:]))


def addon_pins() -> None:
    """Every add-on in k8s/platform/addons.yaml has an exact version, and step 06 shows the same ones."""
    try:
        import yaml
    except ImportError:
        general.record("SKIP", "Add-on charts pinned, and step 06 lists the same versions", "needs PyYAML")
        return
    charts = yaml.safe_load((HERE / "k8s" / "platform" / "addons.yaml").read_text(encoding="utf-8"))["charts"]
    page = (HERE / "blueprint" / "06-platform-add-ons.md").read_text(encoding="utf-8")
    code, out, _ = run(["tools/addons.py"])
    unlisted = sorted({str(c["version"]) for c in charts if c.get("version")} - set(re.findall(r"\| (v?\d+\.\d+\.\d+) \|", page)))
    outcome(code == 0 and not unlisted, "Add-on charts pinned, and step 06 lists the same versions",
            f"run `python3 tools/addons.py`: {out[-200:]}; versions missing from step 06's table: {unlisted}")


def terraform_text() -> None:
    """Without Terraform installed: every root pins its versions and declares what it uses (CI validates)."""
    problems = []
    for root in sorted({p.parent for p in (HERE / "terraform").rglob("*.tf")}):
        text = "".join(f.read_text(encoding="utf-8") for f in root.glob("*.tf"))
        rel = root.relative_to(HERE)
        if "required_version" not in text or not re.search(r'version\s*=\s*"~>', text):
            problems.append(f"{rel}: pin required_version and providers with ~>")
        undeclared = set(re.findall(r"\bvar\.([a-z0-9_]+)", text)) - set(re.findall(r'variable\s+"([a-z0-9_]+)"', text))
        if undeclared:
            problems.append(f"{rel}: undeclared variables {sorted(undeclared)}")
        if re.search(r'(secret|password|access_key)\s*=\s*"[^"$]+"', text, re.I):
            problems.append(f"{rel}: a literal secret value; use the vault")
    outcome(not problems, "Terraform roots pin versions, declare their variables, hold no secrets", "; ".join(problems))


def beginner_labs() -> None:
    """The beginner labs' unit tests: the agent, memory, sandbox, web API, eval gate and file checks."""
    app = HERE / "beginner-labs" / "app"
    p = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=app,
                       capture_output=True, text=True, timeout=300)
    ran = re.search(r"Ran (\d+) tests?", p.stderr)
    outcome(p.returncode == 0, f"Beginner labs unit tests ({ran.group(1) if ran else '?'} tests)",
            "run `python3 -m unittest discover -s tests -v` in beginner-labs/app and read the first failure: "
            + " | ".join(p.stderr.strip().splitlines()[-3:]))


def main() -> int:
    print("Production LLM Blueprint pre-flight\n")
    general.python_version()
    if sys.version_info < (3, 10):
        return 1
    for step in (general.unit_tests, general.lab_demos, labs_and_exercises, pictures, eval_gate, tools,
                 manifests, addon_pins, terraform_text, beginner_labs, general.links, general.mermaid):
        step()
    failed = sum(r[0] == "FAIL" for r in general.results)
    total = len(general.results)
    verdict = " Ready to teach." if not failed else f" {failed} to fix: read the Fix lines above."
    print(f"\n{total - failed} of {total} checks passed or skipped." + verdict)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
