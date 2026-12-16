#!/usr/bin/env python3
"""
Generate the animated SVG pictures for the problem-to-production module (problem-to-production/assets/).

No third-party dependencies. Run from the repository root:

    python3 problem-to-production/tools/gen_visuals.py

It reuses the drawing helpers and colour palette from tools/gen_visuals.py (read-only), so these pictures
match the rest of the repository. Each picture has a text equivalent in visual-guide.md.
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.dirname(MODULE)
OUT_DIR = os.path.join(MODULE, "assets")
sys.path.insert(0, os.path.join(ROOT, "tools"))

from gen_visuals import C, story_flow  # noqa: E402

STAGES = [
    {"label": "1 Requirements", "sub": "problem, EARS\nnever list", "color": C["channel"],
     "caption": "Stage 1: agree the problem in numbers and write every requirement so a test can pass or fail it."},
    {"label": "2 Planning", "sub": "token costs\nmodel strategy", "color": C["router"],
     "caption": "Stage 2: price every call, decide which model runs where, and write the evals before the code."},
    {"label": "3 Design", "sub": "ADRs, threats\ncapacity", "color": C["agent"],
     "caption": "Stage 3: architecture, threat model with both OWASP lists, and customers turned into replicas."},
    {"label": "4 Sandbox", "sub": "Docker, vLLM\nsmoke test", "color": C["data"],
     "caption": "Stage 4: a real open-weight serving stack on a laptop. Meet the failures here, not in production."},
    {"label": "5 Development", "sub": "gateway, routing\nevals in CI", "color": C["tool"],
     "caption": "Stage 5: thin slices through every layer. The tool gateway, not the prompt, is the control."},
    {"label": "6 Preprod", "sub": "load test\nred team", "color": C["guard"],
     "caption": "Stage 6: find the knee, plan from the last step inside the SLO, and catch regressions before customers do."},
    {"label": "7 Readiness", "sub": "SLO alerts\nrunbooks, drills", "color": C["obs"],
     "caption": "Stage 7: burn-rate alerts, tested failover, kill switches. One open blocker means no-go."},
    {"label": "8 Go-live", "sub": "canary gates\nauto rollback", "color": C["human"],
     "caption": "Stage 8: 1%, 5%, 25%, 50%, 100% with automatic gates, then the improvement loop for ever."},
]

SUPPLY = [
    {"label": "Choose", "sub": "licence, evals\nsize, context", "color": C["router"],
     "caption": "Choose an open-weight model by licence and your own evals, not by a leaderboard."},
    {"label": "Pin and mirror", "sub": "exact revision\ninternal store", "color": C["data"],
     "caption": "Download one exact revision once, check the hashes, and keep it in your own registry."},
    {"label": "Scan", "sub": "safetensors only\nno remote code", "color": C["guard"],
     "caption": "Reject pickle weight files and unreviewed remote code: both can run code on load."},
    {"label": "Evaluate", "sub": "golden, safety\nPII, injection", "color": C["agent"],
     "caption": "Run the full eval suite on the exact weights and quantisation you will serve."},
    {"label": "Build", "sub": "pinned vLLM\n+ weights", "color": C["tool"],
     "caption": "Bake the weights into an image with a pinned serving engine, or mount them read-only."},
    {"label": "Sign", "sub": "SBOM, signature\nprovenance", "color": C["edge"],
     "caption": "Describe and sign the image so the cluster can refuse anything you didn't build."},
    {"label": "Deploy by digest", "sub": "preprod, then\nproduction", "color": C["obs"],
     "caption": "The same digest runs in preprod and production. Pods never download weights at start."},
]

ZERO_TRUST = [
    {"label": "Sign in", "sub": "customer, MFA\nuser token", "color": C["channel"],
     "caption": "The customer signs in. The token says who they are and which service it is for."},
    {"label": "Exchange", "sub": "short-lived\ndelegated token", "color": C["edge"],
     "caption": "The agent swaps it for a 5-minute token for the tools, with narrow scopes. It never forwards the original."},
    {"label": "Propose", "sub": "model suggests\na tool call", "color": C["router"],
     "caption": "The model proposes a tool call. It may have been tricked by something it read."},
    {"label": "Gateway", "sub": "audience, scope\nlimits, step-up", "color": C["guard"],
     "caption": "The gateway checks the token, the scope, the limits and the step-up age. Default deny."},
    {"label": "Person", "sub": "one-time code\nor approval", "color": C["human"],
     "caption": "Money moves only after the customer's one-time code, and large amounts after a colleague approves."},
    {"label": "Tool", "sub": "user ID from\nthe token", "color": C["tool"],
     "caption": "The tool runs as the customer, with the ID from the token, over mutual TLS."},
    {"label": "Audit", "sub": "who, what, for whom\nwhy", "color": C["obs"],
     "caption": "Every decision is logged, so you can show a regulator exactly what happened and why."},
]

ROLLOUT = [
    {"label": "Eval gate", "sub": "all suites\nmust pass", "color": C["agent"],
     "caption": "The release takes no traffic until it passes the full offline eval suite."},
    {"label": "1%", "sub": "staff first\nwait for data", "color": C["data"],
     "caption": "At 1% errors and quality can roll back at once; latency and cost wait for enough requests."},
    {"label": "5%", "sub": "compare with\ncurrent version", "color": C["data"],
     "caption": "Each step compares the canary with the current version: errors, quality, p95, cost per task."},
    {"label": "25%", "sub": "p95 +38%\nrollback", "color": C["guard"],
     "caption": "In lab 8 a 900-token longer prompt raised p95 by 38% at 25%. The canary rolled back by itself."},
    {"label": "Postmortem", "sub": "blameless\nnew eval case", "color": C["human"],
     "caption": "The postmortem adds a prompt-size check and a cost gate. Every incident leaves a new test behind."},
    {"label": "100%", "sub": "hypercare, then\nimprove", "color": C["obs"],
     "caption": "The fixed release goes to 100%, hypercare runs two weeks, and the improvement loop never stops."},
]


def stage_map() -> str:
    return story_flow("From problem to production: eight stages, eight exit gates",
                      "Each stage has a real incident, steps, deliverables, a lab and a gate", STAGES, per_row=4)


def model_supply() -> str:
    return story_flow("The model supply chain: from open weights to a pod you can trust",
                      "Every step answers one question an auditor will ask", SUPPLY, per_row=4)


def zero_trust() -> str:
    return story_flow("Zero trust in one turn: the model proposes, the gateway decides",
                      "Transfer 500 to Sam, step by step", ZERO_TRUST, per_row=4)


def rollout() -> str:
    return story_flow("A canary that rolls itself back",
                      "Lab 8: prompt v12 against v11", ROLLOUT, per_row=3)


PICTURES = {
    "stage-map.svg": stage_map,
    "model-supply.svg": model_supply,
    "zero-trust-turn.svg": zero_trust,
    "canary-rollout.svg": rollout,
}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name, fn in PICTURES.items():
        path = os.path.join(OUT_DIR, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(fn())
        print("wrote", os.path.relpath(path, ROOT))


if __name__ == "__main__":
    main()
