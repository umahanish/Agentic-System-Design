#!/usr/bin/env python3
"""Sample local app: a release gate that asks the shared DevOps tools whether a build may ship.

    python apps/release_gate.py orders-api 2.4.1         -> BLOCKED, exit code 1
    python apps/release_gate.py customer-portal 1.8.0    -> PASSED with warnings, exit code 0

It is what an application team builds on a shared MCP platform: an ordinary program
(no AI in it) that signs in as a service account, finds the servers in the registry
and calls their tools. The same calls work from a CI pipeline.

Checks, all through the gateway:
  1. nexus  check_policy   the artifact: advisories, licence, snapshot
  2. sast   quality_gate   no critical or high code findings
  3. dast   get_alerts     no high-risk web alerts on the service
  4. kb     search_kb      a runbook for every blocker

Exit codes: 0 passed, 1 blocked, 2 could not check.
Credentials: HUB_CLIENT_ID and HUB_CLIENT_SECRET, else .hub/credentials/release-gate.txt.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from mcphub.client import HubClient, HubError, ToolCallError   # noqa: E402


def dast_target_for(dast, service: str) -> str | None:
    for scan in dast.call_tool("list_scans")["scans"]:
        if f"//{service}." in scan["target"] or scan["target"].rstrip("/").endswith(f"//{service}"):
            return scan["target"]
    return None


def runbook(kb, query: str) -> str:
    hits = kb.call_tool("search_kb", {"query": query, "limit": 1})["results"]
    return f"{hits[0]['title']} ({hits[0]['resource']})" if hits else "no runbook found"


def gate(hub: HubClient, component: str, version: str) -> tuple[int, list[str]]:
    registry = hub.registry()
    down = [s["name"] for s in registry["servers"] if s["health"] != "up" and s["name"] in ("nexus", "sast", "dast", "kb")]
    if down:
        raise HubError(f"these servers are down: {', '.join(down)} (python hub.py status)")
    nexus, sast, dast, kb = (hub.session(n) for n in ("nexus", "sast", "dast", "kb"))
    blockers: list[tuple[str, str]] = []   # (text, search words for a runbook)
    warnings: list[str] = []
    lines = [f"# Release gate: {component} {version}", ""]

    policy = nexus.call_tool("check_policy", {"name": component, "version": version})
    lines.append(f"- Artifact policy (nexus): **{policy['verdict']}**")
    blockers += [(v, v.split(" ")[0] + " policy waiver") for v in policy["violations"]]
    warnings += policy["warnings"]

    try:
        result = sast.call_tool("quality_gate", {"project": component})
        lines.append(f"- SAST quality gate: **{'pass' if result['passed'] else 'fail'}** {result['counts']}")
        if not result["passed"]:
            findings = sast.call_tool("get_findings", {"project": component, "min_severity": "high"})["findings"]
            blockers += [(f"SAST {f['severity']}: {f['title']} at {f['file']}:{f['line']}", f["rule_id"]) for f in findings]
        if result["counts"]["medium"]:
            warnings.append(f"{result['counts']['medium']} medium SAST finding(s)")
    except ToolCallError as exc:
        warnings.append(f"no SAST scan: {exc}")
        lines.append("- SAST quality gate: **no scan**")

    target = dast_target_for(dast, component)
    if target is None:
        warnings.append(f"no DAST scan found for {component}")
        lines.append("- DAST: **no scan**")
    else:
        alerts = dast.call_tool("get_alerts", {"target": target, "min_risk": "low"})["alerts"]
        high = [a for a in alerts if a["risk"] == "high"]
        lines.append(f"- DAST ({target}): **{'fail' if high else 'pass'}**, {len(alerts)} alert(s) low or above")
        blockers += [(f"DAST high: {a['name']} ({a['cwe']})", f"{a['plugin_id']} {a['name']}") for a in high]
        warnings += [f"DAST {a['risk']}: {a['name']}" for a in alerts if a["risk"] in ("medium", "low")]

    lines.append("")
    if blockers:
        lines.append(f"## BLOCKED: {len(blockers)} blocker(s)")
        for text, query in blockers:
            lines.append(f"- {text}\n  Runbook: {runbook(kb, query)}")
    else:
        lines.append("## PASSED")
    if warnings:
        lines.append("\nWarnings (do not block):")
        lines += [f"- {w}" for w in warnings]
    lines.append(f"\nChecked as '{registry['you']['client']}' through {hub.url}")
    return (1 if blockers else 0), lines


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("component")
    parser.add_argument("version")
    parser.add_argument("--out", help="also write the report to this .md file (inside the current folder)")
    args = parser.parse_args(argv)
    try:
        hub = HubClient.from_env("release-gate")
        code, lines = gate(hub, args.component, args.version)
    except HubError as exc:   # ToolCallError is a HubError
        print(f"Could not check the release: {exc}", file=sys.stderr)
        return 2
    report = "\n".join(lines)
    print(report)
    if args.out:
        write_report(args.out, report)
    return code


def write_report(name: str, report: str) -> None:
    """Write the report inside the current folder only, so a bad --out cannot overwrite other files."""
    base = Path.cwd().resolve()
    target = (base / name).resolve()
    if not target.is_relative_to(base) or target.suffix.lower() not in (".md", ".txt"):
        raise SystemExit(f"--out must be a .md or .txt file inside {base}")
    target.write_text(report + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
