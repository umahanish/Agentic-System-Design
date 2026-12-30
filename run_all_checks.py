"""Run every offline check in the repository with one command.

    python run_all_checks.py

Runs, with no API key and no cost:
  1. Inference Engineering's and Agent Harness Engineering's own run_all_checks.py
  2. Beyond Prompt Engineering's unit tests
  3. The starter code's unit tests and the mock evals for all five domains
  4. tools/check_deploy.py (every Kubernetes and Compose YAML file parses)
  5. Relative links in README.md, ACCESSIBILITY.md and programme/
  6. The LLM-to-graph lesson's own run_all_checks.py
  7. The Problem to Production playbook's own run_all_checks.py
  8. The interview preparation part's own run_all_checks.py
  9. The Machine Learning Foundations module's own run_all_checks.py
 10. The Self-Improving Agents module's own run_all_checks.py
 11. The Production LLM Blueprint's own run_all_checks.py (labs, evals gate, overlays, Terraform text)
 12. The healthcare Google Cloud build guide's own run_all_checks.py (clinical safety suite, rules)
 13. The local MCP hub's own run_all_checks.py (starts the real hub on free ports and calls it)

A check whose Python packages are missing is reported as SKIP with the install
command. Set REQUIRE_ALL=1 (as CI does) to count a skip as a failure.
"""
from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REQUIRE_ALL = os.environ.get("REQUIRE_ALL") == "1"
CHECKS = "run_all_checks.py"  # each module's own pre-flight script
DOMAINS = ["healthcare", "banking", "airline", "ecommerce", "insurance"]
results: list[str] = []


def record(status: str, name: str, detail: str = "") -> None:
    results.append(status)
    print(f"{status:4} {name}" + (f"  ({detail})" if detail else ""), flush=True)


def run(name: str, cmd: list[str], cwd: Path, needs: tuple[str, ...] = (), install: str = "") -> None:
    lacking = [m for m in needs if importlib.util.find_spec(m) is None]
    if lacking:
        record("FAIL" if REQUIRE_ALL else "SKIP", name, f"needs {', '.join(lacking)}: {install}")
        return
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    env.pop("ANTHROPIC_API_KEY", None)  # the checks must never spend money
    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=900)
    output = (proc.stdout + proc.stderr).strip().splitlines()
    if proc.returncode == 0:
        record("PASS", name, output[-1] if output else "")
    else:
        record("FAIL", name, " | ".join(output[-6:]))


def check_links() -> None:
    files = [ROOT / "README.md", ROOT / "ACCESSIBILITY.md", *sorted((ROOT / "programme").rglob("*.md"))]
    broken = []
    for md in files:
        for target in re.findall(r"\[[^\]]*\]\(([^)\s]+)\)", md.read_text(encoding="utf-8")):
            if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                continue
            path = urllib.parse.unquote(target.split("#", 1)[0])
            if path and not (md.parent / path).exists():
                broken.append(f"{md.relative_to(ROOT)} -> {target}")
    record("FAIL" if broken else "PASS", "Relative links",
           "; ".join(broken[:5]) if broken else f"{len(files)} files")


def main() -> int:
    py = sys.executable
    print(f"Python {sys.version.split()[0]} at {py}\n")
    run("Inference Engineering checks", [py, CHECKS], ROOT / "inference-engineering")
    run("Agent Harness Engineering checks", [py, CHECKS], ROOT / "agent-harness-engineering")
    run("LLM-to-graph lesson checks", [py, "-m", "run_all_checks"], ROOT / "llm-to-graph")
    run("Problem to Production playbook checks", [py, CHECKS], ROOT / "problem-to-production")
    run("Interview preparation checks", [py, CHECKS], ROOT / "interview-prep")
    run("Machine Learning Foundations checks", [py, CHECKS], ROOT / "ml-foundations")
    run("Self-Improving Agents checks", [py, CHECKS], ROOT / "self-improving-agents")
    run("Production LLM Blueprint checks", [py, CHECKS], ROOT / "production-llm-blueprint")
    run("Healthcare GCP build guide checks", [py, CHECKS], ROOT / "01-healthcare" / "gcp-agentic-platform")
    run("Local MCP hub checks", [py, CHECKS], ROOT / "local-mcp-hub")
    run("Beyond Prompt Engineering unit tests", [py, "-m", "unittest", "discover", "-s", "tests"],
        ROOT / "beyond-prompt-engineering" / "code")
    run("Starter code unit tests", [py, "-m", "unittest", "discover", "tests"], ROOT / "implementations")
    for domain in DOMAINS:
        run(f"Starter code mock evals: {domain}", [py, "run.py", "--domain", domain, "--mock", "--evals"],
            ROOT / "implementations")
    run("Deploy files parse", [py, "tools/check_deploy.py"], ROOT, needs=("yaml",),
        install="python -m pip install pyyaml -c constraints.txt")
    check_links()
    failed, skipped = results.count("FAIL"), results.count("SKIP")
    print(f"\n{results.count('PASS')} passed, {failed} failed, {skipped} skipped")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
