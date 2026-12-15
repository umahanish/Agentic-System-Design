#!/usr/bin/env python3
"""
Generate the animated SVG pictures for the LLM-to-graph lesson (llm-to-graph/assets/).

No third-party dependencies. Run from the repository root:

    python3 llm-to-graph/tools/gen_visuals.py

It reuses the drawing helpers and colour palette from tools/gen_visuals.py and
tools/gen_course_visuals.py (read-only), so these pictures match the rest of the repository.
The tradeoffs picture is computed from the lab engine in llm-to-graph/labs/ladder, so it changes
when you change the lab's assumptions and run this again.
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.dirname(MODULE)
OUT_DIR = os.path.join(MODULE, "assets")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(MODULE, "labs"))

from gen_visuals import C, story_flow, svg_doc, t  # noqa: E402
from gen_course_visuals import GREY, INK, MUTED, arrow_defs, grow_bar  # noqa: E402

from ladder.metrics import run_stage, summarise  # noqa: E402

ORDER = ["llm", "prompt", "agent", "loop", "graph"]
NAMES = {"llm": "LLM", "prompt": "Prompt", "agent": "Agent", "loop": "Loop", "graph": "Graph"}
COLOR = {"llm": C["channel"], "prompt": C["data"], "agent": C["agent"], "loop": C["router"], "graph": "#b45309"}

LADDER = [
    {"label": "LLM", "sub": "one call\nthe text only", "color": COLOR["llm"],
     "caption": "LLM: a general-purpose computer you program in English. Cheap and fast, but it knows nothing of yours."},
    {"label": "Prompt", "sub": "instructions, examples\nyour documents", "color": COLOR["prompt"],
     "caption": "Prompt: add your rules and documents. More tokens per call, still one call, still no live data."},
    {"label": "Agent", "sub": "tools; the model\nchooses each step", "color": COLOR["agent"],
     "caption": "Agent: tools for live data and actions. Handles the unforeseen; cost, latency and risk now vary per run."},
    {"label": "Loop", "sub": "check, give feedback\nretry, then act", "color": COLOR["loop"],
     "caption": "Loop: a checker and retries raise quality. Worst-case calls multiply; it needs a budget and a stop rule."},
    {"label": "Graph", "sub": "nodes and edges\nin code", "color": COLOR["graph"],
     "caption": "Graph: you draw the path; the model fills narrow nodes. Predictable and auditable, but only the paths you drew."},
]

HELPDESK_GRAPH = [
    {"label": "Classify", "sub": "model node\nfixed label list", "color": C["router"],
     "caption": "A narrow model call picks one label from a fixed list, or says unknown."},
    {"label": "Route", "sub": "edge in code\nunknown -> person", "color": C["edge"],
     "caption": "The router is code. A label with no edge goes to a person, never to a guess."},
    {"label": "Look up", "sub": "KB + account\nin parallel", "color": C["tool"],
     "caption": "Knowledge-base and account lookups run at the same time: only the slower one adds latency."},
    {"label": "Decide action", "sub": "a rule in code\nfrom live data", "color": C["edge"],
     "caption": "The action follows from the account state by a rule a person can read and test."},
    {"label": "Draft reply", "sub": "model node\nsmall prompt", "color": C["router"],
     "caption": "The model writes the reply from one article, not the whole knowledge base."},
    {"label": "Validate", "sub": "code check\nredraft once", "color": C["guard"],
     "caption": "Code checks the draft matches the action; one redraft, then stop. A small loop inside one node."},
    {"label": "Policy gate", "sub": "privileged ->\nhuman approves", "color": C["human"],
     "caption": "Ordering a laptop or granting data access always waits for a person, on every run."},
    {"label": "Act and log", "sub": "run the action\nfull trace", "color": C["obs"],
     "caption": "The action runs and every node is in the trace, so an auditor can replay the path."},
]


def ladder() -> str:
    return story_flow("From LLM to graph: what each step adds, and what it costs",
                      "A teaching ladder for the system you build around a model", LADDER)


def helpdesk_graph() -> str:
    return story_flow("The helpdesk graph from the lab",
                      "The model fills two narrow nodes; code routes, looks up, decides and enforces policy",
                      HELPDESK_GRAPH, per_row=4)


def tradeoffs() -> str:
    rows = {s: summarise(s, run_stage(s)) for s in ORDER}
    panels = [
        ("Correct", "correct", lambda v: f"{v:.0%}", 1.0),
        ("$ per 1,000 tickets", "usd_per_1k", lambda v: f"${v:.0f}" if v >= 10 else f"${v:.2f}", None),
        ("p95 latency (s)", "p95_s", lambda v: f"{v:.0f}" if v >= 10 else f"{v:.1f}", None),
        ("Repeatable path", "same_path", lambda v: f"{v:.0%}", 1.0),
    ]
    w, h = 1160, 500
    dur = 12
    pw, gap, left, base, tall = 250, 30, 40, 380, 230
    body = [arrow_defs(), t(w / 2, 40, "Every step up is a tradeoff", 22, "bold"),
            t(w / 2, 66, "The same 15 helpdesk tickets, 20 runs each, measured by the lab (mock model, Sonnet 5.5 prices)",
              14, "normal", MUTED)]
    for p, (head, key, show, top) in enumerate(panels):
        x0 = left + p * (pw + gap)
        top = top or max(r[key] for r in rows.values()) * 1.1
        body.append(f'<rect x="{x0}" y="92" width="{pw}" height="{base - 60}" rx="12" fill="#f8fafc" stroke="#e2e8f0"/>')
        body.append(t(x0 + pw / 2, 118, head, 15, "bold", INK))
        bw = 34
        for i, s in enumerate(ORDER):
            v = rows[s][key]
            bh = max(2, tall * v / top) if top else 2
            bx = x0 + 18 + i * (bw + 12)
            a = 0.04 + i * 0.16
            body.extend([
                grow_bar(bx, base, bw, bh, COLOR[s], a, dur),
                f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0" '
                f'keyTimes="0;{a + 0.08:.3f};{a + 0.1:.3f};0.94;1" dur="{dur}s" repeatCount="indefinite"/>'
                + t(bx + bw / 2, base - bh - 6, show(v), 11, "bold", INK) + '</g>',
                t(bx + bw / 2, base + 18, NAMES[s], 11, "normal", GREY),
            ])
    notes = ["Prompt beats a bare LLM but can't read live data. The agent can, but varies and sometimes acts unsafely.",
             "The loop is the most correct and the slowest at p95. The graph is cheap and repeatable, but hands off what it has no path for."]
    for k, n in enumerate(notes):
        body.append(t(w / 2, 440 + k * 22, n, 13, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "Every step up is a tradeoff: correct, cost, latency and repeatability by stage")


PICTURES = {
    "llm-to-graph.svg": ladder,
    "helpdesk-graph.svg": helpdesk_graph,
    "tradeoffs.svg": tradeoffs,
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
