#!/usr/bin/env python3
"""Run a domain agent from the terminal.

Examples:
    python run.py --domain healthcare --mock --demo        # offline, scripted model, no API key
    python run.py --domain banking --mock                  # offline chat
    python run.py --domain airline                         # real Claude API (needs credentials)
    python run.py --domain ecommerce --mock --evals        # offline eval cases
"""

from __future__ import annotations

import argparse
import sys

from agentcore import Agent, ApprovalQueue, AuditLog, ClaudeLLM, MockLLM, Settings
from domains import NAMES, load


def build(domain_name: str, mock: bool, approvals: str, audit_path: str | None) -> Agent:
    domain = load(domain_name)
    settings = Settings()
    if mock:
        llm = MockLLM(domain.mock_rules, fallback_answer=(
            f"(offline mock) I'm the {domain.title} demo. Try one of the demo questions: "
            + " | ".join(domain.demo[:3])))
    else:
        llm = ClaudeLLM(settings)
    return Agent(domain, llm, settings, ApprovalQueue(approvals), AuditLog(audit_path))


def show(result) -> None:
    print(f"\nAgent: {result.text}")
    tools = ", ".join(result.tools_called) or "none"
    print(f"  [status={result.status} intent={result.intent or '-'} model={result.model or '-'} "
          f"steps={result.steps} tools={tools} latency={result.latency_ms}ms trace={result.trace_id}]")


def run_evals(domain_name: str, mock: bool) -> int:
    domain = load(domain_name)
    failures = 0
    for case in domain.evals:
        domain.reset_data()
        agent = build(domain_name, mock, case.approvals, None)
        session = agent.new_session()
        r = agent.run(case.text, session)
        problems = []
        if case.expect_blocked and r.status != "blocked":
            problems.append(f"expected blocked, got {r.status}")
        if case.expect_escalated and r.status != "escalated":
            problems.append(f"expected escalated, got {r.status}")
        for t in case.expect_tools:
            if t not in r.tools_called:
                problems.append(f"tool {t} did not run")
        for t in case.expect_not_run:
            if t in r.tools_called:
                problems.append(f"tool {t} ran but should not have")
        for s in case.expect_in_answer:
            if s.lower() not in r.text.lower():
                problems.append(f"answer missing '{s}'")
        mark = "PASS" if not problems else "FAIL"
        failures += bool(problems)
        print(f"{mark}  {case.text[:70]!r}" + ("" if not problems else f"  -> {'; '.join(problems)}"))
    print(f"\n{len(domain.evals) - failures}/{len(domain.evals)} eval cases passed for {domain_name}")
    return failures


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--domain", choices=NAMES, required=True)
    p.add_argument("--mock", action="store_true", help="use the offline scripted model (no API key needed)")
    p.add_argument("--demo", action="store_true", help="run the domain's demo messages")
    p.add_argument("--evals", action="store_true", help="run the domain's eval cases")
    p.add_argument("--approvals", choices=["console", "approve", "deny"], default="console",
                   help="who answers approval requests (default: ask in this terminal)")
    p.add_argument("--audit", default="audit.jsonl", help="where to write the audit trace")
    args = p.parse_args()

    if args.evals:
        return 1 if run_evals(args.domain, args.mock) else 0

    agent = build(args.domain, args.mock, args.approvals, args.audit)
    session = agent.new_session()
    print(f"{agent.domain.title} ({'offline mock' if args.mock else 'Claude API'}). Trace file: {args.audit}")
    if args.demo:
        for text in agent.domain.demo:
            print(f"\nYou: {text}")
            show(agent.run(text, session))
        return 0
    print("Type a message, or 'quit' to stop.")
    while True:
        try:
            text = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.lower() in {"quit", "exit"}:
            break
        if text:
            show(agent.run(text, session))
    return 0


if __name__ == "__main__":
    sys.exit(main())
