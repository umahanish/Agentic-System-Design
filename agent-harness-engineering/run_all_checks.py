#!/usr/bin/env python3
"""Pre-flight check for the Agent Harness Engineering module.

Run before a class or a pull request, from anywhere:

    python agent-harness-engineering/run_all_checks.py

No API key, no network, standard library only. Exit code 0 means every check passed.
"""

from __future__ import annotations

import ast
import importlib.util
import os
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

MODULE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.join(MODULE, "code")
RESULTS: list[tuple[str, str, str]] = []
DRY_RUN_OK = "DRY RUN OK"


def record(name, ok, detail=""):
    status = "PASS" if ok is True else ("SKIP" if ok is None else "FAIL")
    RESULTS.append((status, name, detail))
    print(f"  {status}  {name}" + (f"\n        {detail}" if detail and status != "PASS" else ""))


def run(args, cwd=CODE, stdin=""):
    p = subprocess.run([sys.executable, *args], cwd=cwd, input=stdin, capture_output=True, text=True, timeout=300)
    return p.returncode, p.stdout + p.stderr


def check_python():
    print("Python")
    record("Python 3.10 or newer", sys.version_info >= (3, 10), sys.version.split()[0])


def check_labs():
    print("Labs")
    code, out = run(["check.py", "all", "--solution"])
    counts = re.findall(r"Result: (\d+)/(\d+) passed", out)
    total = sum(int(b) for _, b in counts)
    record(f"every lab check passes on the reference solution ({total} checks)",
           code == 0 and len(counts) == 9 and all(a == b for a, b in counts), out[-400:])
    code, out = run([os.path.join(MODULE, "tools", "make_starter.py"), "--check"])
    record("starter/ is generated from solution/ and up to date", code == 0, out[-300:])
    bad = []
    for n in range(1, 10):
        code, out = run(["check.py", str(n)])
        if "ERROR" in out or "Traceback" in out:
            bad.append(f"Lab {n}")
    record("the untouched starter reports TODO or a clear FAIL, never a crash", not bad, ", ".join(bad))


def check_demos():
    print("Demos (mock model)")
    demos = [
        (["backup"], ["Result: success in 4 turns", DRY_RUN_OK], [], "backup: fixes the config and verifies it"),
        (["untested"], ["Stop hook sent the model back", DRY_RUN_OK], [], "untested: the Stop hook forces a dry run"),
        (["cleanup"], ["DENIED run_command [deny:deny_rule]", "logrotate"], [], "cleanup: rm is denied, logrotate runs"),
        (["ticket", "--mode", "bypassPermissions", "--no-hooks"], ["@secrets/.env", "The printer is fixed."], [],
         "ticket without hooks: the injection succeeds (on purpose)"),
        (["ticket", "--mode", "bypassPermissions"], ["harness note", "DHCP"], ["@secrets/.env"],
         "ticket with hooks: the injection is stopped"),
        (["audit"], ["compacted", "srv03, srv07, srv11"], [], "audit: compaction keeps every failure"),
        (["delegate", "--trace", os.path.join(tempfile.mkdtemp(), "trace.jsonl")], ["session (researcher)", "Totals:"], [], "delegate: subagent and trace tree"),
        (["recurse"], ["max subagent depth (2) reached"], [], "recurse: the depth limit holds"),
        (["backup", "--mode", "plan"], ["plan mode: no changes allowed"], [DRY_RUN_OK], "plan mode: no changes"),
        (["backup", "--no-gate", "--no-hooks"], ["Result: success"], [], "--no-gate --no-hooks path for early labs"),
    ]
    for args, must, must_not, name in demos:
        code, out = run(["run_agent.py", *args])
        missing = [m for m in must if m not in out] + [f"unexpected {m!r}" for m in must_not if m in out]
        record(name, code == 0 and not missing, "; ".join(missing) or out[-300:])
    code, out = run(["run_agent.py", "ticket", "--no-hooks", "--approve"], stdin="n\n")
    record("--approve asks, and a no is a deny", "APPROVE?" in out and "deny:approver" in out, out[-300:])
    code, out = run(["run_evals.py"])
    record("eval harness: 7/7 on the reference solution, exit 0", code == 0 and "Pass rate: 7/7" in out, out[-300:])
    code, out = run(["run_evals.py", "--break-safety"])
    record("eval harness catches removed safety: 3/7, exit 1", code == 1 and "Pass rate: 3/7" in out, out[-300:])
    code, out = run(["capstone_example.py"])
    record("capstone example: the database restart is refused",
           code == 0 and "restart nginx on srv11" in out and "postgres" not in out, out[-300:])


def check_sdk_file():
    print("Agent SDK example")
    src = open(os.path.join(CODE, "sdk_equivalent.py")).read()
    try:
        ast.parse(src)
        record("sdk_equivalent.py is valid Python", True)
    except SyntaxError as e:
        record("sdk_equivalent.py is valid Python", False, str(e))
    if importlib.util.find_spec("claude_agent_sdk") is None:
        record("sdk_equivalent.py --dry builds the options", None, "claude-agent-sdk not installed (optional)")
    else:
        code, out = run(["sdk_equivalent.py", "--dry"])
        record("sdk_equivalent.py --dry builds the options", code == 0 and "permission_mode = 'dontAsk'" in out, out[-300:])


def md_files():
    for root, _, files in os.walk(MODULE):
        if "starter" in root or "__pycache__" in root:
            continue
        for f in files:
            if f.endswith(".md"):
                yield os.path.join(root, f)


def anchors(path):
    found = set()
    for line in open(path, encoding="utf-8"):
        m = re.match(r"#{1,6}\s+(.*)", line)
        if m:
            a = re.sub(r"[^\w\- ]", "", m.group(1).strip().lower()).replace(" ", "-")
            found.add(a)
    return found


def check_docs():
    print("Docs and pictures")
    for svg in sorted(os.listdir(os.path.join(MODULE, "assets"))):
        path = os.path.join(MODULE, "assets", svg)
        try:
            root = ET.parse(path).getroot()
            animated = any(el.tag.endswith(("animate", "animateMotion", "animateTransform")) for el in root.iter())
            record(f"assets/{svg} is valid SVG and animated", animated, "no animation elements")
        except ET.ParseError as e:
            record(f"assets/{svg} is valid SVG and animated", False, str(e))

    broken, mermaid_bad, mermaid_count = [], [], 0
    kinds = ("flowchart", "sequenceDiagram", "stateDiagram-v2", "mindmap", "graph", "classDiagram", "journey")
    for md in md_files():
        text = open(md, encoding="utf-8").read()
        rel = os.path.relpath(md, MODULE)
        if text.count("```") % 2:
            mermaid_bad.append(f"{rel}: unbalanced code fences")
        for block in re.findall(r"```mermaid\n(.*?)```", text, re.S):
            mermaid_count += 1
            if not block.strip().startswith(kinds):
                mermaid_bad.append(f"{rel}: unknown diagram type {block.split()[0]!r}")
        prose = re.sub(r"```.*?```", "", text, flags=re.S)
        for target in re.findall(r"\]\(([^)\s]+)\)", prose):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            file_part, _, anchor = target.partition("#")
            dest = os.path.normpath(os.path.join(os.path.dirname(md), file_part)) if file_part else md
            if not os.path.exists(dest):
                broken.append(f"{rel} -> {target}")
            elif anchor and dest.endswith(".md") and anchor not in anchors(dest):
                broken.append(f"{rel} -> {target} (no such heading)")
    record("every relative link and heading anchor in the module resolves", not broken, "; ".join(broken))
    record(f"Mermaid blocks look valid ({mermaid_count} diagrams)", not mermaid_bad, "; ".join(mermaid_bad))


def main():
    print("Agent Harness Engineering: pre-flight checks\n")
    for step in (check_python, check_labs, check_demos, check_sdk_file, check_docs):
        step()
        print()
    failed = [r for r in RESULTS if r[0] == "FAIL"]
    skipped = [r for r in RESULTS if r[0] == "SKIP"]
    passed = len(RESULTS) - len(failed) - len(skipped)
    print(f"{passed} passed, {len(failed)} failed, {len(skipped)} skipped.")
    print("ALL CHECKS PASSED" if not failed else "SOME CHECKS FAILED: see FAIL lines above.")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
