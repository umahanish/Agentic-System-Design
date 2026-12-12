#!/usr/bin/env python3
"""Stage 2 demo: one automated workflow, the same one you build in n8n and Power Automate.

    trigger (new ticket) -> redact PII -> classify -> route -> respond

    python stage2_workflow.py --mock                 # rules classifier, no API key
    python stage2_workflow.py                        # Claude classifier (structured JSON output)
    python stage2_workflow.py --mock --json          # full results as JSON
    python stage2_workflow.py --send http://localhost:5678/webhook-test/ticket-triage
                                                     # post the sample tickets to your n8n workflow
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import urllib.request

from bpe import DATA_DIR
from bpe.llm import get_llm
from bpe.triage import triage

ROUTE_LABEL = {"page_on_call": "PAGE ON-CALL", "notify_soc": "NOTIFY SOC", "team_queue": "team queue"}


def load_tickets() -> list[dict[str, str]]:
    return json.loads((DATA_DIR / "tickets.json").read_text(encoding="utf-8"))


def send(url: str, tickets: list[dict[str, str]], raw: bool = False) -> list[dict]:
    """POST each ticket to the workflow's webhook and print what the workflow answered."""
    results = []
    for t in tickets:
        req = urllib.request.Request(url, data=json.dumps(t).encode(), method="POST",
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            body = json.loads(r.read().decode())
        results.append(body)
        if raw:
            print(json.dumps(body))
        else:
            print(f"{t['id']}: HTTP {r.status} {body.get('priority')} {body.get('category')} -> {body.get('action')}")
    return results


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mock", action="store_true", help="use the rules classifier (no API key)")
    ap.add_argument("--json", action="store_true", help="print full results as JSON")
    ap.add_argument("--send", metavar="URL", help="POST the sample tickets to an n8n webhook URL instead")
    ap.add_argument("--today", help="pretend today is YYYY-MM-DD (to show the change freeze)", default="2026-12-18")
    args = ap.parse_args()
    tickets = load_tickets()
    if args.send:
        send(args.send, tickets, raw=args.json)
        return
    llm = None if args.mock else get_llm(mock=False)
    today = dt.date.fromisoformat(args.today)
    results = [triage(t, llm=llm, today=today) for t in tickets]
    if args.json:
        print(json.dumps(results, indent=2))
        return
    print(f"Classifier: {'rules (offline)' if llm is None else llm.model}   today={today}")
    print(f"{'ticket':<7} {'pri':<4} {'category':<15} {'route':<13} {'team':<27} PII removed")
    for r in results:
        print(f"{r['id']:<7} {r['priority']:<4} {r['category']:<15} {ROUTE_LABEL[r['route']]:<13} {r['team']:<27} "
              f"{', '.join(r['pii_found']) or '-'}")
        if r.get("draft_reply"):
            print(f"        draft reply (waits for a person to approve): {r['draft_reply']}")
        if r.get("note"):
            print(f"        note: {r['note']}")


if __name__ == "__main__":
    main()
