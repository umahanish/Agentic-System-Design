#!/usr/bin/env python3
"""
Generate the animated SVG pictures for the interview-prep module (interview-prep/assets/).

No third-party dependencies. Run from the repository root:

    python3 interview-prep/tools/gen_visuals.py

It reuses the drawing helpers and colour palette from tools/gen_visuals.py (read-only), so these pictures
match the rest of the repository. The question map is drawn from the question banks, so it changes when
questions are added; the checks fail if the picture is out of date.
"""

from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.dirname(MODULE)
OUT_DIR = os.path.join(MODULE, "assets")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.append(HERE)

from gen_visuals import C, story_flow, svg_doc, t  # noqa: E402
import questions  # noqa: E402

INK = "#0f172a"
MUTED = "#475569"

FRAMEWORK = [
    {"label": "1 Clarify", "sub": "users, actions\ndata, rules", "color": C["channel"],
     "caption": "Ask three to five questions that change the design. State assumptions when told 'you decide'."},
    {"label": "2 Quantify", "sub": "per second, tokens\ncost, latency", "color": C["router"],
     "caption": "Turn words into numbers: 1 million a day is about 12 a second, and the peak is 3 to 6 times that."},
    {"label": "3 Sketch", "sub": "boxes and one\nrequest's path", "color": C["agent"],
     "caption": "Draw the user, the systems of record and one request's path. Say what is code and what is the model."},
    {"label": "4 Go deep", "sub": "the two or three\nhardest parts", "color": C["tool"],
     "caption": "Design the hard parts properly: identity, tools, retrieval, evals. Name a trade-off for each choice."},
    {"label": "5 Break it", "sub": "outage, injection\ncost, people", "color": C["guard"],
     "caption": "Walk through how it fails and what limits the damage. Interviewers remember this step."},
    {"label": "6 Measure", "sub": "evals, SLOs\nsafe releases", "color": C["obs"],
     "caption": "Offline evals gate releases, online metrics tie to the business, and every change goes out as a canary."},
]

LOOPS = [
    {"label": "Screen", "sub": "recruiter and\nhiring manager", "color": C["channel"],
     "caption": "Both roles: your background, the size of systems you owned, and why this role."},
    {"label": "Coding", "sub": "practical code\nAPIs, data", "color": C["agent"],
     "caption": "Almost always for FDE; lighter or optional for many architect roles."},
    {"label": "System design", "sub": "agentic or ML\nsystem at scale", "color": C["router"],
     "caption": "Architects often get two design rounds; FDEs get one, closer to 'make this work at a customer'."},
    {"label": "Case", "sub": "break a vague\nproblem down", "color": C["data"],
     "caption": "An open-ended business problem to decompose: common in FDE loops."},
    {"label": "Role-play", "sub": "a customer who\npushes back", "color": C["human"],
     "caption": "FDE loops almost always include a client simulation: discovery, scoping and saying no well."},
    {"label": "Behavioural", "sub": "ownership\ninfluence", "color": C["obs"],
     "caption": "STAR stories with numbers: mistakes, disagreements, customers and leading without authority."},
]

PLAN = [
    {"label": "Week 1", "sub": "framework\nnumbers, AR, RG", "color": C["agent"],
     "caption": "Learn the six steps and the numbers. Answer the first architecture and RAG questions aloud."},
    {"label": "Week 2", "sub": "security, evals\ncost and scale", "color": C["guard"],
     "caption": "Go deep on identity for agents, eval gates, new threats and the cost of a request."},
    {"label": "Week 3", "sub": "operations, ML\ncustomers, designs", "color": C["tool"],
     "caption": "Operations and ML scenarios. FDEs role-play the customer bank; architects draw two whiteboard cases."},
    {"label": "Week 4", "sub": "stories and\nthree mocks", "color": C["human"],
     "caption": "Write six STAR stories and do three scored mocks. Aim for 3 or more on every rubric line."},
]


def answer_framework() -> str:
    return story_flow("Answer any scenario question in six steps",
                      "The same steps work for a 5-minute question and a 45-minute design round", FRAMEWORK, per_row=3)


def interview_loops() -> str:
    return story_flow("What an Architect or FDE interview loop usually contains",
                      "Loops differ by company: ask the recruiter which rounds you will get", LOOPS, per_row=3)


def prep_plan() -> str:
    return story_flow("Four weeks to interview-ready",
                      "About 8 hours a week next to a job", PLAN, per_row=4)


def question_map() -> str:
    """Bar chart of questions per topic, split by role, drawn from the banks."""
    qs = questions.load()
    codes = list(questions.TOPICS)
    w, h = 1000, 520
    left, base, bar_w, gap = 90, 430, 52, 28
    top = max(sum(q.topic == c for q in qs) for c in codes)
    scale = 300 / top
    body = [t(w / 2, 40, f"{len(qs)} scenario questions in {len(codes)} topics", 22, "bold", INK),
            t(w / 2, 66, "Each bar shows how many questions suit each role (a question can suit both)", 14,
              "normal", MUTED)]
    for i in range(0, top + 1, 2):
        y = base - i * scale
        body.append(f'<line x1="{left - 10}" y1="{y:.1f}" x2="{w - 40}" y2="{y:.1f}" stroke="#e2e8f0"/>')
        body.append(t(left - 18, y + 5, str(i), 12, "normal", MUTED, "end"))
    for n, code in enumerate(codes):
        x = left + n * (bar_w + gap)
        arch = sum(q.topic == code and "Architect" in q.roles for q in qs)
        fde = sum(q.topic == code and "FDE" in q.roles for q in qs)
        for k, (count, colour) in enumerate(((arch, C["agent"]), (fde, C["human"]))):
            bh = count * scale
            bx = x + k * (bar_w / 2 + 2)
            delay = 0.15 * n + 0.08 * k
            body.append(
                f'<rect x="{bx:.1f}" y="{base - bh:.1f}" width="{bar_w / 2 - 2:.1f}" height="{bh:.1f}" rx="3" '
                f'fill="{colour}" fill-opacity="0.85" opacity="0"><animate attributeName="opacity" values="0;1" '
                f'dur="0.6s" begin="{delay:.2f}s" fill="freeze"/></rect>')
            if count:
                body.append(t(bx + bar_w / 4 - 1, base - bh - 6, str(count), 11, "bold", colour))
        body.append(t(x + bar_w / 2, base + 22, code, 14, "bold", INK))
    body.append(f'<rect x="{w - 330}" y="84" width="14" height="14" rx="3" fill="{C["agent"]}"/>')
    body.append(t(w - 310, 96, "Architect", 13, "normal", INK, "start"))
    body.append(f'<rect x="{w - 220}" y="84" width="14" height="14" rx="3" fill="{C["human"]}"/>')
    body.append(t(w - 200, 96, "Forward deployed engineer", 13, "normal", INK, "start"))
    short = {"AR": "architecture and tools", "RG": "RAG", "EV": "evaluation", "SG": "security",
             "SC": "cost and scale", "OB": "operations", "ML": "ML fundamentals", "FD": "customer scenarios",
             "BH": "behavioural", "WB": "whiteboard cases", "TH": "emerging threats"}
    names = [f"{c} {short.get(c, '')}" for c in codes]
    body.append(t(w / 2, h - 40, "   ".join(names[:6]), 13, "normal", MUTED))
    body.append(t(w / 2, h - 18, "   ".join(names[6:]), 13, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "Questions per topic and role")


def scoring_rubric() -> str:
    dims = ["Problem framing", "Technical depth", "Safety and risk", "Measurement", "Communication",
            "Customer handling (FDE)"]
    levels = [("1 Not yet", C["bad"]), ("2 Developing", C["tool"]), ("3 Hire: Core", C["agent"]),
              ("4 Hire: Senior", C["ok"])]
    w, h = 1000, 470
    x0, y0, cw, rh = 260, 110, 175, 50
    body = [t(w / 2, 40, "Score every answer on the same dimensions, 1 to 4", 22, "bold", INK),
            t(w / 2, 66, "Write one sentence of evidence for each score", 14, "normal", MUTED)]
    for j, (label, colour) in enumerate(levels):
        body.append(t(x0 + j * cw + cw / 2, y0 - 12, label, 14, "bold", colour))
    for i, dim in enumerate(dims):
        y = y0 + i * rh
        body.append(t(x0 - 20, y + rh / 2 + 5, dim, 15, "bold", INK, "end"))
        for j, (_, colour) in enumerate(levels):
            delay = 0.2 * i + 0.1 * j
            body.append(
                f'<rect x="{x0 + j * cw + 4}" y="{y + 4}" width="{cw - 8}" height="{rh - 8}" rx="8" fill="{colour}" '
                f'fill-opacity="{0.10 + 0.08 * j:.2f}" stroke="{colour}" opacity="0"><animate attributeName="opacity" '
                f'values="0;1" dur="0.5s" begin="{delay:.2f}s" fill="freeze"/></rect>')
    body.append(t(w / 2, h - 22, "A 1 on safety and risk is 'not yet' at any average when the agent takes actions",
                  14, "bold", C["guard"]))
    return svg_doc(w, h, "\n".join(body), "Scoring rubric: five dimensions plus customer handling, scored 1 to 4")


PICTURES = {
    "answer-framework.svg": answer_framework,
    "interview-loops.svg": interview_loops,
    "prep-plan.svg": prep_plan,
    "question-map.svg": question_map,
    "scoring-rubric.svg": scoring_rubric,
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
