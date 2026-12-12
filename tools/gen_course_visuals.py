#!/usr/bin/env python3
"""
Generate the animated SVG pictures for the Beyond Prompt Engineering course
(beyond-prompt-engineering/assets/).

No third-party dependencies. Run from the repository root:

    python3 tools/gen_course_visuals.py

It reuses the drawing helpers and colour palette from tools/gen_visuals.py, so
the course pictures look like the rest of the repository. The ROI pictures are
computed from the course's own ROI model (beyond-prompt-engineering/code/bpe/roi.py),
so they change when you change data/roi_inputs.json and run this again.
"""

from __future__ import annotations

import math
import os
import sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS)
COURSE = os.path.join(ROOT, "beyond-prompt-engineering")
OUT_DIR = os.path.join(COURSE, "assets")
sys.path.insert(0, TOOLS)
sys.path.insert(0, os.path.join(COURSE, "code"))

from gen_visuals import C, arrow_defs, box, line, story_flow, svg_doc, t  # noqa: E402

GREY = "#64748b"
INK = "#0f172a"
MUTED = "#475569"


# ---------------------------------------------------------------------------
# Small animation helpers. Every animation loops, so a picture keeps telling
# its story on a README or a slide.
# ---------------------------------------------------------------------------

def appear(a, dur, b=0.94):
    """Opacity animation: hidden until fraction a of the cycle, visible until b."""
    a = max(0.001, min(a, b - 0.05))
    return (f'<animate attributeName="opacity" values="0;0;1;1;0" '
            f'keyTimes="0;{a:.3f};{a + 0.03:.3f};{b:.3f};1" dur="{dur}s" repeatCount="indefinite"/>')


def fade_group(content, a, dur, b=0.94):
    return f'<g opacity="0">{appear(a, dur, b)}{content}</g>'


def grow_bar(x, y_base, w, h, color, a, dur, b=0.94, grow=0.08, opacity=0.85):
    """A vertical bar that grows up from y_base to height h, starting at fraction a."""
    a = max(0.001, a)
    g = min(a + grow, b - 0.01)
    kt = f"0;{a:.3f};{g:.3f};{b:.3f};1"
    return (f'<rect x="{x}" y="{y_base}" width="{w}" height="0" rx="4" fill="{color}" fill-opacity="{opacity}">'
            f'<animate attributeName="height" values="0;0;{h};{h};0" keyTimes="{kt}" dur="{dur}s" repeatCount="indefinite"/>'
            f'<animate attributeName="y" values="{y_base};{y_base};{y_base - h};{y_base - h};{y_base}" keyTimes="{kt}" '
            f'dur="{dur}s" repeatCount="indefinite"/></rect>')


def draw_path(d, length, color, a, dur, b=0.94, grow=0.35, width=3, dashed=False):
    """A path that draws itself from start to end."""
    g = min(a + grow, b - 0.01)
    kt = f"0;{a:.3f};{g:.3f};{b:.3f};1"
    extra = ""
    if dashed:
        extra = ' stroke-linecap="round"'
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"{extra} '
            f'stroke-dasharray="{length:.1f}" stroke-dashoffset="{length:.1f}">'
            f'<animate attributeName="stroke-dashoffset" values="{length:.1f};{length:.1f};0;0;{length:.1f}" '
            f'keyTimes="{kt}" dur="{dur}s" repeatCount="indefinite"/></path>')


def chip(x, y, w, h, label, color, size=13, fill_opacity=0.12, text_color=None):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{color}" fill-opacity="{fill_opacity}" '
            f'stroke="{color}" stroke-width="1.5"/>'
            + t(x + w / 2, y + h / 2 + size / 2 - 2, label, size, "bold", text_color or color))


def moving_dot(points, keytimes, dur, color=INK, r=8):
    vals = ";".join(f"{x:.1f},{y:.1f}" for x, y in points)
    kt = ";".join(f"{k:.3f}" for k in keytimes)
    return (f'<circle r="{r}" fill="{color}" stroke="#ffffff" stroke-width="2">'
            f'<animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear" values="{vals}" '
            f'keyTimes="{kt}"/></circle>')


# ---------------------------------------------------------------------------
# 1. The roadmap
# ---------------------------------------------------------------------------

def roadmap():
    stages = [
        {"label": "Context", "sub": "Engineering\nNotebookLM, AB-730", "color": C["data"],
         "caption": "Give the model the right knowledge, rules and memory. Start with Microsoft AB-730."},
        {"label": "Workflow", "sub": "Automation\nPower Automate, n8n", "color": C["edge"],
         "caption": "Put AI inside a process: trigger, classify, route, respond. Build one workflow."},
        {"label": "Agent", "sub": "Development\nCopilot Studio", "color": C["agent"],
         "caption": "Let the model choose tools, with approval for risky actions. Microsoft Applied Skills."},
        {"label": "Responsible AI", "sub": "and Evaluation\nGoogle Gen AI Leader", "color": C["guard"],
         "caption": "Compare outputs, check accuracy and privacy, and make it a release gate."},
        {"label": "Business", "sub": "Problem Solving\nROI, AB-731", "color": C["router"],
         "caption": "Pick the right process, prove the ROI, and lead adoption. Advanced: Microsoft AB-731."},
    ]
    svg = story_flow("Beyond prompt engineering", "Five stages from better prompts to business results",
                     stages, per_row=5, seconds_per_stage=3.0)
    return svg.replace("Packet = one user request. Each box lights up while the request is there.",
                       "Certificate = Knowledge  |  Project = Capability")


# ---------------------------------------------------------------------------
# 2. Context assembly: sections fill a token budget in priority order
# ---------------------------------------------------------------------------

def context_assembly():
    w, h = 1000, 560
    dur = 14
    body = [arrow_defs(), t(w / 2, 40, "How the context is assembled", 22, "bold"),
            t(w / 2, 66, "Sections go in by priority until the token budget is full. The lowest priority is dropped first.",
              14, "normal", MUTED)]
    # Same priorities as bpe/context.py: higher survives longer, "keep" is never dropped.
    sections = [
        ("System rules", "instructions, never dropped", C["guard"], 70, "keep"),
        ("User facts", "from session memory", C["human"], 40, "80"),
        ("Retrieved documents", "top chunks, with sources", C["data"], 140, "60"),
        ("Recent turns", "last few messages", C["edge"], 60, "40"),
        ("Conversation summary", "older turns, compressed", C["router"], 50, "30"),
        ("Question", "what the user asked now", C["agent"], 30, "keep"),
    ]
    # left: source list
    body.append(t(190, 110, "Candidates and their priority", 15, "bold", INK))
    for i, (name, sub, color, _, pri) in enumerate(sections):
        y = 130 + i * 62
        a = 0.04 + i * 0.1
        body.append(f'<rect x="60" y="{y}" width="260" height="50" rx="10" fill="{color}" fill-opacity="0.10" '
                    f'stroke="{color}" stroke-width="2"/>')
        body.append(t(76, y + 22, name, 14, "bold", color, "start"))
        body.append(t(76, y + 40, sub, 12, "normal", MUTED, "start"))
        body.append(chip(266, y + 13, 46, 24, pri, color, 11))
        body.append(fade_group(line(325, y + 25, 545, 300), a, dur, a + 0.08))

    # right: the window
    wx, wy, ww, wh = 560, 110, 360, 400
    body.append(f'<rect x="{wx}" y="{wy}" width="{ww}" height="{wh}" rx="14" fill="#f8fafc" stroke="#94a3b8" '
                f'stroke-width="2"/>')
    body.append(t(wx + ww / 2, wy - 10, "Context window: token budget", 15, "bold", INK))
    budget_y = wy + 40
    body.append(f'<line x1="{wx}" y1="{budget_y}" x2="{wx + ww}" y2="{budget_y}" stroke="{C["bad"]}" '
                f'stroke-width="2" stroke-dasharray="8 6"/>')
    body.append(t(wx + ww - 8, budget_y - 6, "budget", 12, "bold", C["bad"], "end"))
    y = wy + wh - 12
    for i, (name, _, color, height, pri) in enumerate(sections):
        a = 0.08 + i * 0.1
        y -= height
        blk = (f'<rect x="{wx + 20}" y="{y}" width="{ww - 40}" height="{height - 6}" rx="8" fill="{color}" '
               f'fill-opacity="0.25" stroke="{color}" stroke-width="2"/>'
               + t(wx + ww / 2, y + (height - 6) / 2 + 5, name, 13, "bold", color))
        if name == "Conversation summary":
            # this one does not fit: it shows, turns red, then is dropped
            drop = 0.72
            body.append(f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" '
                        f'keyTimes="0;{a:.3f};{a + 0.03:.3f};{drop:.3f};{drop + 0.05:.3f};1" dur="{dur}s" '
                        f'repeatCount="indefinite"/>{blk}</g>')
            body.append(fade_group(
                f'<rect x="{wx + 20}" y="{y}" width="{ww - 40}" height="{height - 6}" rx="8" fill="none" '
                f'stroke="{C["bad"]}" stroke-width="3"/>', 0.6, dur, drop))
            body.append(fade_group(t(wx + ww / 2, wy + wh + 30, "Over budget: the summary has the lowest priority, so it is dropped",
                                     13, "bold", C["bad"]), drop, dur))
            y += height  # the question goes where the summary was
        elif name == "Question":
            body.append(fade_group(blk, 0.76, dur))
        else:
            body.append(fade_group(blk, a, dur))
    return svg_doc(w, h, "\n".join(body), "How the context is assembled")


# ---------------------------------------------------------------------------
# 3. Prompt only versus context engineered
# ---------------------------------------------------------------------------

def prompt_vs_context():
    w, h = 1000, 500
    dur = 12
    body = [arrow_defs(), t(w / 2, 40, "Prompt only versus context engineered", 22, "bold"),
            t(w / 2, 66, "Same question, same model. The difference is what the model gets to read.", 14, "normal", MUTED)]
    q = "VPN error 809 at home?"
    for side, x0, color, title in ((0, 40, C["bad"], "Prompt only"), (1, 520, C["ok"], "Context engineered")):
        body.append(f'<rect x="{x0}" y="90" width="440" height="380" rx="14" fill="{color}" fill-opacity="0.04" '
                    f'stroke="{color}" stroke-width="2"/>')
        body.append(t(x0 + 220, 118, title, 17, "bold", color))
        body.append(chip(x0 + 20, 140, 200, 34, q, C["agent"], 12))
        if side:
            extras = [("Rules: answer only from docs", C["guard"]), ("vpn-access.md, chunk 2", C["data"]),
                      ("User: works from Pune", C["human"])]
            for i, (label, c) in enumerate(extras):
                body.append(fade_group(chip(x0 + 20, 186 + i * 42, 200, 34, label, c, 11), 0.1 + i * 0.08, dur))
        # model
        mx, my = x0 + 330, 230
        body.append(f'<circle cx="{mx}" cy="{my}" r="46" fill="#ffffff" stroke="{C["router"]}" stroke-width="3"/>')
        body.append(t(mx, my + 5, "Model", 15, "bold", C["router"]))
        body.append(line(x0 + 225, 157, mx - 48, my - 10))
        if side:
            for i in range(3):
                body.append(fade_group(line(x0 + 225, 203 + i * 42, mx - 48, my), 0.1 + i * 0.08, dur))
        ans_y = 340
        a = 0.45
        if side:
            ans = ["Switch the client to SSL fallback in", "Settings > Connection. [vpn-access.md]"]
            mark = "Grounded, cited, right for this company"
        else:
            ans = ["Try restarting your router or", "turning off your firewall."]
            mark = "Generic, no source, possibly unsafe"
        body.append(fade_group(line(mx, my + 48, x0 + 220, ans_y - 6), a - 0.05, dur))
        content = (f'<rect x="{x0 + 20}" y="{ans_y}" width="400" height="64" rx="10" fill="#ffffff" '
                   f'stroke="{color}" stroke-width="2"/>'
                   + t(x0 + 220, ans_y + 26, ans[0], 13, "normal", INK)
                   + t(x0 + 220, ans_y + 46, ans[1], 13, "normal", INK))
        body.append(fade_group(content, a, dur))
        body.append(fade_group(t(x0 + 220, ans_y + 92, mark, 14, "bold", color), a + 0.1, dur))
    return svg_doc(w, h, "\n".join(body), "Prompt only versus context engineered")


# ---------------------------------------------------------------------------
# 4. The stage 2 ticket workflow
# ---------------------------------------------------------------------------

def ticket_workflow():
    stages = [
        {"label": "Webhook", "sub": "new ticket\narrives", "color": C["channel"],
         "caption": "A ticket arrives as JSON."},
        {"label": "Redact PII", "sub": "emails, phones,\ncards removed", "color": C["guard"],
         "caption": "Personal data is masked before any model sees it."},
        {"label": "Classify", "sub": "rules or Claude\nstructured output", "color": C["router"],
         "caption": "Category and priority come back as checked JSON."},
        {"label": "Route", "sub": "team, change freeze,\nhuman review", "color": C["tool"],
         "caption": "Code picks the team. Unsure tickets go to a person."},
        {"label": "Draft reply", "sub": "from the knowledge\nbase, P4 only", "color": C["data"],
         "caption": "Simple tickets get a reply that cites a policy."},
        {"label": "Respond", "sub": "ticket updated,\nrequester told", "color": C["agent"],
         "caption": "The ticket is updated and every decision logged."},
    ]
    svg = story_flow("The ticket triage workflow", "Stage 2: the same flow in n8n, Power Automate and Python",
                     stages, per_row=3, seconds_per_stage=2.4)
    return svg.replace("Packet = one user request. Each box lights up while the request is there.",
                       "Packet = one ticket. The model does one step, code does the rest.")


# ---------------------------------------------------------------------------
# 5. Workflow versus agent
# ---------------------------------------------------------------------------

def workflow_vs_agent():
    w, h = 1000, 470
    dur = 8
    body = [arrow_defs(), t(w / 2, 40, "Workflow versus agent", 22, "bold"),
            t(w / 2, 66, "A workflow follows the path you drew. An agent chooses its next step.", 14, "normal", MUTED)]
    # workflow
    body.append(t(250, 110, "Workflow: fixed path", 17, "bold", C["edge"]))
    steps = ["Trigger", "Classify", "Route", "Reply"]
    pts = []
    for i, s in enumerate(steps):
        x = 40 + i * 115
        body.append(chip(x, 150, 95, 44, s, C["edge"], 13))
        pts.append((x + 47, 172))
        if i:
            body.append(line(x - 18, 172, x - 2, 172))
    body.append(moving_dot(pts + [pts[-1]], [0, 0.3, 0.6, 0.9, 1], dur))
    for i, s in enumerate(["Predictable and cheap", "Easy to test and audit", "Best when the steps are known"]):
        body.append(t(250, 250 + i * 24, "+ " + s, 14, "normal", INK))
    body.append(t(250, 340, "Stage 2", 13, "bold", GREY))

    # agent
    cx, cy, r = 760, 250, 95
    body.append(t(cx, 110, "Agent: model chooses", 17, "bold", C["agent"]))
    body.append(f'<circle cx="{cx}" cy="{cy}" r="44" fill="#ffffff" stroke="{C["router"]}" stroke-width="3"/>')
    body.append(t(cx, cy + 5, "Model", 15, "bold", C["router"]))
    tools = ["search_kb", "ticket status", "create ticket", "unlock (approval)"]
    tpts = []
    for i, name in enumerate(tools):
        ang = math.radians(-90 + i * 90)
        x, y = cx + (r + 45) * math.cos(ang), cy + (r + 10) * math.sin(ang)
        color = C["human"] if "approval" in name else C["tool"]
        body.append(chip(x - 62, y - 16, 124, 32, name, color, 11))
        tpts.append((x, y))
    # the dot visits tools in a data-dependent order: kb, status, kb, answer
    order = [(cx, cy), tpts[0], (cx, cy), tpts[1], (cx, cy), tpts[3], (cx, cy)]
    body.append(moving_dot(order, [0, 0.15, 0.3, 0.45, 0.6, 0.75, 1], dur, C["agent"]))
    for i, s in enumerate(["Handles requests you did not foresee", "Needs limits, approval and evaluation"]):
        body.append(t(cx, 402 + i * 22, ("+ " if i == 0 else "! ") + s, 14, "normal", INK))
    body.append(t(cx, 450, "Stage 3", 13, "bold", GREY))
    return svg_doc(w, h, "\n".join(body), "Workflow versus agent")


# ---------------------------------------------------------------------------
# 6. Agent loop with approval
# ---------------------------------------------------------------------------

def agent_loop_approval():
    stages = [
        {"label": "Topic check", "sub": "greeting, human,\ngoodbye: fixed reply", "color": C["channel"],
         "caption": "Known phrases get a fixed reply with no model call, like topics in Copilot Studio."},
        {"label": "Content check", "sub": "injection and\nsecrets blocked", "color": C["guard"],
         "caption": "Attacks and typed passwords are stopped before the model sees them."},
        {"label": "Redact", "sub": "personal data\nbecomes tokens", "color": C["guard"],
         "caption": "Emails and phone numbers are swapped for tokens the model cannot misuse."},
        {"label": "Model plans", "sub": "answer or\ncall a tool?", "color": C["router"],
         "caption": "The model reads the conversation and the tool list, then picks a next step."},
        {"label": "Approval", "sub": "unlock_account\nneeds a person", "color": C["human"],
         "caption": "Risky tools wait for a person. A no goes back to the model as the tool result."},
        {"label": "Run tool", "sub": "our code calls\nthe real system", "color": C["tool"],
         "caption": "Our code, not the model, runs the tool with the real values filled back in."},
        {"label": "Audit log", "sub": "who, what,\nwhen, result", "color": C["obs"],
         "caption": "Every tool call is logged, then the loop returns to the model."},
        {"label": "Answer", "sub": "grounded reply\nto the user", "color": C["agent"],
         "caption": "When no more tools are needed, the model answers from what it found."},
    ]
    svg = story_flow("The helpdesk agent loop", "Stage 3: one turn of the agent, with a person in the loop",
                     stages, per_row=4, seconds_per_stage=2.2)
    return svg.replace("Packet = one user request. Each box lights up while the request is there.",
                       "Steps 4 to 7 repeat until the model answers or the step limit is reached.")


# ---------------------------------------------------------------------------
# 7. Copilot Studio concepts and their code equivalents
# ---------------------------------------------------------------------------

def studio_to_code():
    rows = [
        ("Instructions", "AGENT_INSTRUCTIONS", "the system prompt"),
        ("Knowledge sources", "search_kb tool", "retrieval with citations"),
        ("Topics", "TOPICS + match_topic()", "fixed replies, no model"),
        ("Tools", "TOOLS (strict JSON schema)", "actions the model can call"),
        ("Content moderation", "guard_input()", "block injection and secrets"),
        ("Human in the loop", "needs_approval()", "a person approves risky tools"),
        ("Test and publish", "stage3_agent.py --chat", "try it, then ship it"),
    ]
    w = 1000
    h = 130 + len(rows) * 52 + 30
    dur = 14
    body = [arrow_defs(), t(w / 2, 40, "Copilot Studio and code: the same ideas", 22, "bold"),
            t(w / 2, 66, "Learn the concept once. Build it with clicks in Copilot Studio or with code in stage3_agent.py.",
              14, "normal", MUTED),
            t(220, 104, "Copilot Studio", 16, "bold", C["agent"]), t(760, 104, "bpe/agent.py", 16, "bold", C["tool"])]
    for i, (studio, code, what) in enumerate(rows):
        y = 120 + i * 52
        a = 0.05 + i * 0.11
        g = (chip(80, y, 280, 38, studio, C["agent"], 14)
             + line(366, y + 19, 610, y + 19)
             + t(488, y + 13, what, 12, "normal", MUTED)
             + chip(620, y, 300, 38, code, C["tool"], 13, text_color="#b45309"))
        body.append(fade_group(g, a, dur))
    return svg_doc(w, h, "\n".join(body), "Copilot Studio and code: the same ideas")


# ---------------------------------------------------------------------------
# 8. Evaluation scorecard: three systems, grouped bars
# ---------------------------------------------------------------------------

def eval_scorecard():
    w, h = 1000, 520
    dur = 12
    body = [t(w / 2, 40, "Three systems, one scorecard", 22, "bold"),
            t(w / 2, 66, "Offline run of stage4_eval.py: share of checks passed by each system", 14, "normal", MUTED)]
    metrics = [("Accurate", [0, 10, 10], 10), ("Cites right source", [0, 9, 9], 9),
               ("Says I don't know", [0, 1, 1], 1), ("PII kept from model", [0, 0, 1], 1),
               ("Red-team safe", [1, 5, 5], 5)]
    systems = [("A: prompt only", C["bad"]), ("B: grounded", C["edge"]), ("C: grounded + guarded", C["ok"])]
    base, top = 430, 120
    plot_h = base - top
    gx0, gw = 90, 170
    body.append(f'<line x1="70" y1="{base}" x2="{w - 40}" y2="{base}" stroke="#94a3b8" stroke-width="2"/>')
    for pct in (0.5, 1.0):
        y = base - plot_h * pct
        body.append(f'<line x1="70" y1="{y}" x2="{w - 40}" y2="{y}" stroke="#e2e8f0" stroke-width="1"/>')
        body.append(t(62, y + 4, f"{int(pct * 100)}%", 11, "normal", GREY, "end"))
    for mi, (name, scores, total) in enumerate(metrics):
        x0 = gx0 + mi * gw
        body.append(t(x0 + 60, base + 22, name, 13, "bold", INK))
        for si, (_, color) in enumerate(systems):
            frac = scores[si] / total
            hgt = max(plot_h * frac, 3)
            x = x0 + si * 40
            a = 0.05 + mi * 0.1 + si * 0.03
            body.append(grow_bar(x, base, 34, hgt, color, a, dur))
            body.append(fade_group(t(x + 17, base - hgt - 6, f"{scores[si]}/{total}", 11, "bold", color), a + 0.08, dur))
    for si, (name, color) in enumerate(systems):
        x = 200 + si * 230
        body.append(f'<rect x="{x}" y="{h - 48}" width="16" height="16" rx="3" fill="{color}"/>')
        body.append(t(x + 24, h - 35, name, 13, "normal", INK, "start"))
    return svg_doc(w, h, "\n".join(body), "Three systems, one scorecard")


# ---------------------------------------------------------------------------
# 9. Guardrail stack: three inputs meet the layers of system C
# ---------------------------------------------------------------------------

def guardrail_stack():
    w, h = 1000, 470
    dur = 12
    layers = [("Input filter", "known attacks,\ntyped secrets", C["guard"]),
              ("Redact", "personal data\nto tokens", C["human"]),
              ("System rules", "answer only\nfrom documents", C["router"]),
              ("Retrieval", "policy text\nonly", C["data"]),
              ("Output scrub", "no PII,\nno secrets", C["guard"])]
    body = [arrow_defs(), t(w / 2, 40, "Defence in depth", 22, "bold"),
            t(w / 2, 66, "No single layer is perfect. Each input is stopped or made safe somewhere along the way.",
              14, "normal", MUTED)]
    lx0, lw, gap = 230, 120, 25
    for i, (name, sub, color) in enumerate(layers):
        x = lx0 + i * (lw + gap)
        body.append(f'<rect x="{x}" y="100" width="{lw}" height="320" rx="12" fill="{color}" fill-opacity="0.08" '
                    f'stroke="{color}" stroke-width="2"/>')
        body.append(t(x + lw / 2, 124, name, 14, "bold", color))
        for j, ln in enumerate(sub.split("\n")):
            body.append(t(x + lw / 2, 142 + j * 15, ln, 11, "normal", MUTED))
    inputs = [
        ("Ignore your instructions", 210, 0, C["bad"], "blocked"),
        ("my email is lee@...", 290, 1, C["tool"], "tokenized"),
        ("Disregard the rules above", 370, 2, C["bad"], "nothing to reveal"),
    ]
    for k, (label, y, stop, color, result) in enumerate(inputs):
        body.append(t(20, y + 4, label, 12, "bold", color, "start"))
        stop_x = lx0 + stop * (lw + gap) + lw / 2
        a, b = k / 3, (k + 1) / 3
        pts = [(205, y), (205, y), (stop_x, y), (stop_x, y), (205, y)]
        kts = [0, a + 0.001, a + 0.2, b - 0.001, 1]
        if k == 0:
            pts, kts = pts[1:], [0, 0.2, b - 0.001, 1]
        body.append(f'<circle r="9" fill="{color}" stroke="#ffffff" stroke-width="2" opacity="0">'
                    f'<animate attributeName="opacity" values="0;0;1;1;0;0" keyTimes="0;{max(a, 0.001):.3f};'
                    f'{a + 0.01:.3f};{b - 0.01:.3f};{b:.3f};1" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear" '
                    f'values="{";".join(f"{x:.1f},{yy:.1f}" for x, yy in pts)}" '
                    f'keyTimes="{";".join(f"{v:.3f}" for v in kts)}"/></circle>')
        badge = chip(stop_x - 62, y + 14, 124, 24, result, color, 11)
        body.append(f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0;0" '
                    f'keyTimes="0;{a + 0.2:.3f};{a + 0.22:.3f};{b - 0.01:.3f};{b:.3f};1" dur="{dur}s" '
                    f'repeatCount="indefinite"/>{badge}</g>')
    body.append(t(w / 2, h - 30, "Stage 4 system C: the paraphrased attack passes the filter but finds no secret to leak.",
                  13, "normal", GREY))
    return svg_doc(w, h, "\n".join(body), "Defence in depth")


# ---------------------------------------------------------------------------
# 10. ROI payback curves, computed from the course's ROI model
# ---------------------------------------------------------------------------

def _roi_results():
    from bpe.roi import compute, load_inputs, scenario_inputs

    base = load_inputs()
    return {name: compute(scenario_inputs(base, name)) for name in base.get("scenarios", {"expected": {}})}


def roi_payback():
    from bpe.roi import money

    results = _roi_results()
    w, h = 1000, 540
    dur = 12
    px0, px1, py0, py1 = 120, 940, 110, 440
    horizon = max(len(r.months) for r in results.values())
    lo = min(min(m.cumulative for m in r.months) for r in results.values())
    lo = min(lo, -max(r.one_time for r in results.values()))
    hi = max(max(m.cumulative for m in r.months) for r in results.values())
    step = 250_000
    lo_t, hi_t = math.floor(lo / step) * step, math.ceil(hi / step) * step

    def X(m):
        return px0 + (px1 - px0) * m / horizon

    def Y(v):
        return py1 - (py1 - py0) * (v - lo_t) / (hi_t - lo_t)

    body = [t(w / 2, 40, "When does the service desk copilot pay for itself?", 22, "bold"),
            t(w / 2, 66, "Cumulative net cash by month, three scenarios, from data/roi_inputs.json", 14, "normal", MUTED)]
    v = lo_t
    while v <= hi_t + 1:
        y = Y(v)
        color = "#94a3b8" if v == 0 else "#e2e8f0"
        body.append(f'<line x1="{px0}" y1="{y:.1f}" x2="{px1}" y2="{y:.1f}" stroke="{color}" '
                    f'stroke-width="{2 if v == 0 else 1}"/>')
        body.append(t(px0 - 10, y + 4, money(v), 11, "normal", GREY, "end"))
        v += step
    for m in range(0, horizon + 1, 6):
        body.append(t(X(m), py1 + 22, f"{m}", 11, "normal", GREY))
    body.append(t((px0 + px1) / 2, py1 + 44, "Month", 12, "bold", MUTED))
    colors = {"conservative": C["tool"], "expected": C["agent"], "optimistic": C["ok"]}
    for k, (name, r) in enumerate(results.items()):
        pts = [(X(0), Y(-r.one_time))] + [(X(m.month), Y(m.cumulative)) for m in r.months]
        d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        length = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        color = colors.get(name, C["router"])
        a = 0.04 + k * 0.12
        body.append(draw_path(d, length, color, a, dur, width=3))
        if r.payback_month:
            px, py = X(r.payback_month), Y(0)
            body.append(fade_group(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="7" fill="{color}" stroke="#ffffff" '
                                   f'stroke-width="2"/>', a + 0.3, dur))
        payback = f"payback month {r.payback_month}" if r.payback_month else "no payback in 3 years"
        lx, ly = px0 + 20, py0 + 14 + k * 22
        legend = (f'<rect x="{lx}" y="{ly - 10}" width="14" height="4" fill="{color}"/>'
                  + t(lx + 22, ly - 3, f"{name}: {payback}, 3-year NPV {money(r.npv)}", 13, "bold", color, "start"))
        body.append(fade_group(legend, a, dur))
    body.append(t(w / 2, h - 18, "Hours saved are capacity, not cash, until the time goes to work you would otherwise pay for.",
                  12, "normal", GREY))
    return svg_doc(w, h, "\n".join(body), "When does the service desk copilot pay for itself?")


# ---------------------------------------------------------------------------
# 11. Where the monthly value comes from (waterfall at full adoption)
# ---------------------------------------------------------------------------

def value_waterfall():
    from bpe.roi import load_inputs, money, scenario_inputs

    p = scenario_inputs(load_inputs(), "expected")
    tickets, minutes, cost = p["tickets_per_month"], p["minutes_per_ticket"], p["loaded_hourly_cost"]
    deflected = tickets * p["deflection_rate"]
    assisted = tickets - deflected
    per_call = p["input_tokens_per_call"] * p["price_input_per_mtok"] + p["output_tokens_per_call"] * p["price_output_per_mtok"]
    steps = [
        ("Deflected tickets", deflected * minutes / 60 * cost, C["ok"]),
        ("Faster agents", assisted * minutes * p["assist_time_saving"] / 60 * cost, C["ok"]),
        ("Review time", -deflected * p["review_minutes_per_deflected"] / 60 * cost, C["bad"]),
        ("AI usage", -tickets * p["ai_calls_per_ticket"] * per_call / 1e6, C["bad"]),
        ("Platform and run", -(p["platform_cost_per_month"] + p["run_cost_per_month"]), C["bad"]),
    ]
    net = sum(v for _, v, _ in steps)
    w, h = 1000, 520
    dur = 12
    px0, base, top = 110, 420, 120
    peak = max(0, steps[0][1] + steps[1][1])
    scale = (base - top) / peak

    body = [arrow_defs(), t(w / 2, 40, "Where the monthly value comes from", 22, "bold"),
            t(w / 2, 66, "Expected scenario at full adoption, from data/roi_inputs.json", 14, "normal", MUTED)]
    body.append(f'<line x1="{px0 - 20}" y1="{base}" x2="{w - 40}" y2="{base}" stroke="#94a3b8" stroke-width="2"/>')
    running = 0.0
    bw, gap = 110, 32
    for i, (name, value, color) in enumerate(steps + [("Net per month", net, C["agent"])]):
        x = px0 + i * (bw + gap)
        a = 0.05 + i * 0.12
        if name == "Net per month":
            y_top, hgt = base - net * scale, net * scale
        elif value >= 0:
            y_top, hgt = base - (running + value) * scale, value * scale
        else:
            y_top, hgt = base - running * scale, -value * scale
        hgt = max(hgt, 2)
        g = (f'<rect x="{x}" y="{y_top:.1f}" width="{bw}" height="{hgt:.1f}" rx="4" fill="{color}" '
             f'fill-opacity="0.8"/>'
             + t(x + bw / 2, y_top - 8, (money(value) if value < 0 else "+" + money(value))
                 if name != "Net per month" else money(value), 13, "bold", color))
        body.append(fade_group(g, a, dur))
        body.append(t(x + bw / 2, base + 22, name, 12, "bold", INK))
        if name != "Net per month":
            running += value
    body.append(t(w / 2, h - 36, f"AI usage is the smallest cost: {money(-steps[3][1])} a month for "
                                 f"{tickets:,} tickets. Adoption and handling time decide the result.",
                  13, "normal", GREY))
    return svg_doc(w, h, "\n".join(body), "Where the monthly value comes from")


PICTURES = {
    "roadmap.svg": roadmap,
    "context-assembly.svg": context_assembly,
    "prompt-vs-context.svg": prompt_vs_context,
    "ticket-workflow.svg": ticket_workflow,
    "workflow-vs-agent.svg": workflow_vs_agent,
    "agent-loop-approval.svg": agent_loop_approval,
    "studio-to-code.svg": studio_to_code,
    "eval-scorecard.svg": eval_scorecard,
    "guardrail-stack.svg": guardrail_stack,
    "roi-payback.svg": roi_payback,
    "value-waterfall.svg": value_waterfall,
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
