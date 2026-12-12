#!/usr/bin/env python3
"""
Generate the animated SVG pictures in assets/.

No third-party dependencies. Run from the repository root:

    python3 tools/gen_visuals.py

Every picture is a plain SVG file with SMIL animation, so it plays directly on
GitHub (in a README image), in any modern browser, and in slide decks that
accept SVG. Change the data in this file and run it again to make your own.
"""

from __future__ import annotations

import math
import os
from xml.sax.saxutils import escape

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets")

FONT = "font-family=\"-apple-system, 'Segoe UI', Helvetica, Arial, sans-serif\""

# Palette: one colour per architecture layer, used the same way in every picture.
C = {
    "channel": "#64748b",   # slate: users and channels
    "edge": "#0ea5e9",      # sky: gateway, identity, rate limits
    "guard": "#ef4444",     # red: guardrails
    "cache": "#14b8a6",     # teal: semantic cache
    "router": "#8b5cf6",    # violet: router and model choice
    "agent": "#2563eb",     # blue: agents and orchestration
    "tool": "#f59e0b",      # amber: tool gateway and systems of record
    "human": "#db2777",     # pink: human in the loop
    "data": "#16a34a",      # green: RAG, CDC, memory
    "obs": "#475569",       # dark slate: observability
    "ok": "#16a34a",
    "bad": "#dc2626",
}


def t(x, y, s, size=14, weight="normal", fill="#0f172a", anchor="middle", extra=""):
    return (f'<text x="{x}" y="{y}" {FONT} font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{escape(s)}</text>')


def svg_doc(w, h, body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{escape(title)}">\n'
            f'<title>{escape(title)}</title>\n'
            f'<rect x="0" y="0" width="{w}" height="{h}" rx="16" fill="#ffffff" stroke="#e2e8f0"/>\n'
            f'{body}\n</svg>\n')


def pulse_values(n_frames, start, stop):
    """opacity keyframes: 0 outside [start, stop), 1 inside. Fractions of the cycle."""
    eps = 0.001
    start = max(start, eps)
    stop = min(stop, 1 - eps)
    return ("0;0;1;1;0;0", f"0;{start - eps:.4f};{start:.4f};{stop:.4f};{stop + eps:.4f};1")


def box(x, y, w, h, label, sub, color, highlight=None):
    """A stage box. highlight = (dur, start_frac, stop_frac) to glow while the packet is here."""
    out = [f'<g>',
           f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="{color}" fill-opacity="0.10" '
           f'stroke="{color}" stroke-width="2"/>']
    if highlight:
        dur, a, b = highlight
        vals, kt = pulse_values(0, a, b)
        out.append(f'<rect x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}" rx="15" fill="{color}" '
                   f'fill-opacity="0.22" stroke="{color}" stroke-width="3" opacity="0">'
                   f'<animate attributeName="opacity" values="{vals}" keyTimes="{kt}" dur="{dur}s" '
                   f'repeatCount="indefinite"/></rect>')
    out.append(t(x + w / 2, y + 26, label, 15, "bold", color if color not in ("#f59e0b",) else "#b45309"))
    for i, line in enumerate(sub.split("\n")):
        out.append(t(x + w / 2, y + 46 + i * 16, line, 12, "normal", "#334155"))
    out.append('</g>')
    return "\n".join(out)


def arrow_defs():
    return ('<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#94a3b8"/></marker></defs>')


def line(x1, y1, x2, y2, dashed=False, color="#94a3b8"):
    d = ' stroke-dasharray="6 5"' if dashed else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="2"{d} '
            f'marker-end="url(#arr)"/>')


# ---------------------------------------------------------------------------
# 1. Story flow: a packet travels through the stages, each stage lights up and a
#    caption tells what happens there. Used for the request lifecycle and for
#    one picture per domain.
# ---------------------------------------------------------------------------

def story_flow(title, subtitle, stages, per_row=5, seconds_per_stage=2.2):
    """stages: list of dicts with label, sub, color, caption."""
    n = len(stages)
    bw, bh, gx, gy = 176, 78, 34, 70
    left, top = 40, 110
    rows = math.ceil(n / per_row)
    width = left * 2 + per_row * bw + (per_row - 1) * gx
    caption_y = top + rows * bh + (rows - 1) * gy + 60
    height = caption_y + 70
    dur = n * seconds_per_stage

    pos = []
    for i in range(n):
        r, c = divmod(i, per_row)
        if r % 2 == 1:  # serpentine: odd rows run right to left
            c = per_row - 1 - c
        pos.append((left + c * (bw + gx), top + r * (bh + gy)))

    body = [arrow_defs(), t(width / 2, 42, title, 22, "bold"), t(width / 2, 70, subtitle, 14, "normal", "#475569")]

    # connectors
    for i in range(n - 1):
        (x1, y1), (x2, y2) = pos[i], pos[i + 1]
        if y1 == y2:
            if x2 > x1:
                body.append(line(x1 + bw, y1 + bh / 2, x2 - 4, y2 + bh / 2))
            else:
                body.append(line(x1, y1 + bh / 2, x2 + bw + 4, y2 + bh / 2))
        else:
            body.append(line(x1 + bw / 2, y1 + bh, x2 + bw / 2, y2 - 4))

    # boxes with timed glow
    for i, s in enumerate(stages):
        a, b = i / n, (i + 1) / n
        x, y = pos[i]
        body.append(box(x, y, bw, bh, s["label"], s.get("sub", ""), s["color"], (dur, a, b)))
        # step number badge
        body.append(f'<circle cx="{x + 14}" cy="{y + 14}" r="11" fill="{s["color"]}"/>')
        body.append(t(x + 14, y + 18.5, str(i + 1), 12, "bold", "#ffffff"))

    # moving packet: travels box centre to box centre, holding at each one
    pts, kts = [], []
    for i in range(n):
        cx, cy = pos[i][0] + bw - 14, pos[i][1] + 14
        a, b = i / n, (i + 1) / n
        hold_end = a + (b - a) * 0.7
        pts += [f"{cx},{cy}", f"{cx},{cy}"]
        kts += [a, hold_end]
    pts.append(pts[-1])
    kts.append(1.0)
    kts[0] = 0.0
    kt = ";".join(f"{k:.4f}" for k in kts)
    body.append(f'<circle r="8" fill="#0f172a" stroke="#ffffff" stroke-width="2">'
                f'<animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear" '
                f'values="{";".join(pts)}" keyTimes="{kt}"/></circle>')

    # captions, one visible at a time
    body.append(f'<rect x="{left}" y="{caption_y - 32}" width="{width - 2 * left}" height="56" rx="10" '
                f'fill="#f8fafc" stroke="#e2e8f0"/>')
    for i, s in enumerate(stages):
        vals, kt = pulse_values(0, i / n, (i + 1) / n)
        body.append(f'<g opacity="0"><animate attributeName="opacity" values="{vals}" keyTimes="{kt}" '
                    f'dur="{dur}s" repeatCount="indefinite"/>'
                    + t(width / 2, caption_y + 2, f"Step {i + 1}: {s['caption']}", 15, "normal", "#0f172a")
                    + '</g>')

    legend = "Packet = one user request. Each box lights up while the request is there."
    body.append(t(width / 2, height - 14, legend, 12, "normal", "#64748b"))
    return svg_doc(width, height, "\n".join(body), title)


# ---------------------------------------------------------------------------
# 2. Agent loop: a dot circles Think -> Act -> Observe, guardrails around it.
# ---------------------------------------------------------------------------

def agent_loop():
    w, h = 760, 600
    cx, cy, r = 380, 320, 150
    nodes = [
        ("Think", "model plans the\nnext step", C["agent"], -90),
        ("Act", "call a tool through\nthe tool gateway", C["tool"], 30),
        ("Observe", "read the result,\nupdate the plan", C["data"], 150),
    ]
    body = [arrow_defs(), t(w / 2, 40, "The agent loop", 22, "bold"),
            t(w / 2, 66, "Repeat until the goal is met, a human is needed, or the step / token budget runs out",
              14, "normal", "#475569")]
    # guardrail ring
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{r + 70}" fill="none" stroke="{C["guard"]}" stroke-width="3" '
                f'stroke-dasharray="10 8"><animateTransform attributeName="transform" type="rotate" '
                f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="40s" repeatCount="indefinite"/></circle>')
    body.append(t(cx, cy + r + 92, "Guardrails, policy and budgets wrap every turn of the loop", 13, "bold", C["guard"]))
    body.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#cbd5e1" stroke-width="3"/>')
    path = (f"M {cx},{cy - r} A {r},{r} 0 1,1 {cx - 0.01},{cy - r}")
    body.append(f'<path id="loopPath" d="{path}" fill="none"/>')
    for name, sub, color, ang in nodes:
        x = cx + r * math.cos(math.radians(ang))
        y = cy + r * math.sin(math.radians(ang))
        body.append(f'<circle cx="{x}" cy="{y}" r="58" fill="#ffffff" stroke="{color}" stroke-width="3"/>')
        body.append(t(x, y - 8, name, 17, "bold", color))
        for i, ln in enumerate(sub.split("\n")):
            body.append(t(x, y + 12 + i * 14, ln, 11, "normal", "#334155"))
    body.append(f'<circle r="10" fill="#0f172a"><animateMotion dur="6s" repeatCount="indefinite" rotate="auto">'
                f'<mpath href="#loopPath"/></animateMotion></circle>')
    body.append(t(cx, cy - 6, "Goal", 16, "bold", "#0f172a"))
    body.append(t(cx, cy + 14, "from the user", 12, "normal", "#475569"))
    # exits
    body.append(t(30, 120, "Exit: answer", 13, "bold", C["ok"], "start"))
    body.append(t(30, 138, "goal met, output checked", 12, "normal", "#475569", "start"))
    body.append(t(585, 120, "Exit: ask a human", 13, "bold", C["human"], "start"))
    body.append(t(585, 138, "risky step needs approval", 12, "normal", "#475569", "start"))
    return svg_doc(w, h, "\n".join(body), "The agent loop")


# ---------------------------------------------------------------------------
# 3. Prototype to production staircase: steps appear one by one.
# ---------------------------------------------------------------------------

def staircase():
    w, h = 1000, 520
    stages = [
        ("0 Prototype", "Days", ["Notebook, 3-5 tools", "Fake data", "Happy path only"], "#94a3b8"),
        ("1 Pilot", "Weeks", ["Real users, small group", "Login, logging, evals", "Humans review everything"], C["edge"]),
        ("2 Production", "Months", ["Gateway, guardrails, HITL", "Router, cache, fallback", "SLOs and on-call"], C["agent"]),
        ("3 Scale: 1M/day", "Ongoing", ["Autoscaling, queues", "Cost per request tuned", "Regional failover"], C["data"]),
    ]
    dur = 12
    body = [t(w / 2, 40, "From prototype to production", 22, "bold"),
            t(w / 2, 66, "Each step adds controls. You only climb when the gate checklist passes.", 14, "normal", "#475569")]
    sw, base = 220, 490
    for i, (name, when, bullets, color) in enumerate(stages):
        x = 40 + i * (sw + 15)
        hgt = 140 + i * 70
        y = base - hgt
        a = 0.05 + i * 0.18
        vals = f"0;0;1;1;0"
        kt = f"0;{a:.3f};{a + 0.06:.3f};0.92;1"
        body.append(f'<g opacity="0"><animate attributeName="opacity" values="{vals}" keyTimes="{kt}" '
                    f'dur="{dur}s" repeatCount="indefinite"/>')
        body.append(f'<rect x="{x}" y="{y}" width="{sw}" height="{hgt}" rx="12" fill="{color}" fill-opacity="0.12" '
                    f'stroke="{color}" stroke-width="2"/>')
        body.append(t(x + sw / 2, y + 28, name, 17, "bold", color))
        body.append(t(x + sw / 2, y + 48, when, 12, "normal", "#64748b"))
        for j, b in enumerate(bullets):
            body.append(t(x + 16, y + 76 + j * 20, "- " + b, 13, "normal", "#0f172a", "start"))
        if i < 3:
            body.append(t(x + sw + 7, y - 8, "gate", 11, "bold", C["guard"]))
        body.append('</g>')
    # climber
    xs = [40 + i * 235 + 110 for i in range(4)]
    ys = [base - (140 + i * 70) - 14 for i in range(4)]
    vals = ";".join(f"{xs[i]},{ys[i]}" for i in [0, 0, 1, 1, 2, 2, 3, 3, 3])
    kt = "0;0.12;0.24;0.30;0.42;0.48;0.60;0.66;1"
    body.append(f'<circle r="9" fill="#0f172a"><animateMotion dur="{dur}s" repeatCount="indefinite" '
                f'values="{vals}" keyTimes="{kt}"/></circle>')
    return svg_doc(w, h, "\n".join(body), "From prototype to production")


# ---------------------------------------------------------------------------
# 4. Defence in depth: attacks enter from the left and are stopped at a layer.
# ---------------------------------------------------------------------------

def guardrail_layers():
    w, h = 1000, 520
    layers = [
        ("Edge and identity", "WAF, OIDC, rate limits", C["edge"]),
        ("Input guardrails", "PII redaction, injection check", C["guard"]),
        ("Policy and tool gateway", "least privilege, limits", C["tool"]),
        ("Human in the loop", "approval, for risky steps", C["human"]),
        ("Output guardrails", "grounding, PII leak, tone", C["router"]),
        ("Audit and monitoring", "traces, alerts, evals", C["obs"]),
    ]
    body = [arrow_defs(), t(w / 2, 40, "Defence in depth: guardrails as layers", 22, "bold"),
            t(w / 2, 66, "No single check is trusted. Each threat is stopped by the first layer built for it.",
              14, "normal", "#475569")]
    x0, y0, lw, lh = 210, 100, 104, 330
    for i, (name, sub, color) in enumerate(layers):
        x = x0 + i * (lw + 8)
        body.append(f'<rect x="{x}" y="{y0}" width="{lw}" height="{lh}" rx="10" fill="{color}" fill-opacity="0.10" '
                    f'stroke="{color}" stroke-width="2"/>')
        words = name.split(" ")
        mid = (len(words) + 1) // 2
        body.append(t(x + lw / 2, y0 + 24, " ".join(words[:mid]), 13, "bold", color))
        body.append(t(x + lw / 2, y0 + 40, " ".join(words[mid:]), 13, "bold", color))
        for j, part in enumerate(sub.split(", ")):
            body.append(t(x + lw / 2, y0 + lh - 46 + j * 14, part, 10.5, "normal", "#334155"))
    core_x = x0 + 6 * (lw + 8)
    body.append(f'<rect x="{core_x}" y="{y0 + 110}" width="70" height="110" rx="10" fill="{C["ok"]}" fill-opacity="0.15" stroke="{C["ok"]}" stroke-width="2"/>')
    body.append(t(core_x + 35, y0 + 160, "Safe", 13, "bold", C["ok"]))
    body.append(t(core_x + 35, y0 + 176, "result", 13, "bold", C["ok"]))

    threats = [
        ("Bot flood", 0, C["bad"]),
        ("'Ignore your rules...'", 1, C["bad"]),
        ("Refund $9,000", 2, C["bad"]),
        ("Pay new payee", 3, C["human"]),
        ("Leak card number", 4, C["bad"]),
    ]
    dur = 10
    for k, (label, stop, color) in enumerate(threats):
        y = y0 + 80 + k * 42
        end_x = x0 + stop * (lw + 8) + 10
        begin = k * 2
        body.append(t(30, y + 4, label, 12.5, "bold", "#0f172a", "start"))
        body.append(f'<circle cx="190" cy="{y}" r="8" fill="{color}" opacity="0">'
                    f'<animate attributeName="cx" values="190;{end_x};{end_x}" keyTimes="0;0.6;1" dur="2s" '
                    f'begin="{begin}s;{begin + dur}s" fill="freeze"/>'
                    f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.05;0.8;1" dur="2s" '
                    f'begin="{begin}s;{begin + dur}s" fill="freeze"/></circle>')
        word = "needs approval" if color == C["human"] else "blocked"
        body.append(f'<g opacity="0">'
                    f'<animate attributeName="opacity" values="0;0;1;1" keyTimes="0;0.55;0.6;1" dur="2s" '
                    f'begin="{begin}s;{begin + dur}s" fill="freeze"/>'
                    f'<animate attributeName="opacity" values="1;0" dur="0.3s" begin="{begin + dur - 0.3}s;'
                    f'{begin + 2 * dur - 0.3}s" fill="freeze"/>'
                    + t(end_x + 12, y + 4, word, 11, "bold", color, "start") + '</g>')
    body.append(t(w / 2, h - 30, "A request that passes every layer reaches the user. Risky steps pause for a person.",
                  13, "normal", "#475569"))
    return svg_doc(w, h, "\n".join(body), "Defence in depth")


# ---------------------------------------------------------------------------
# 5. Semantic cache: a hit returns early, a miss goes to the model and fills the cache.
# ---------------------------------------------------------------------------

def semantic_cache():
    w, h = 960, 400
    body = [arrow_defs(), t(w / 2, 40, "Semantic cache: hit versus miss", 22, "bold"),
            t(w / 2, 66, "Similar non-personal questions reuse an approved answer. Personal data is never cached.",
              14, "normal", "#475569")]
    body.append(box(40, 150, 150, 70, "User", "asks a question", C["channel"]))
    body.append(box(290, 150, 170, 70, "Semantic cache", "embedding similarity\n>= 0.92 and same locale", C["cache"]))
    body.append(box(560, 150, 150, 70, "Agent + model", "full reasoning", C["agent"]))
    body.append(box(780, 150, 140, 70, "Answer", "checked, returned", C["ok"]))
    body.append(line(190, 185, 286, 185))
    body.append(line(460, 185, 556, 185))
    body.append(line(710, 185, 776, 185))
    body.append(f'<path d="M 375,150 C 375,100 850,100 850,146" fill="none" stroke="{C["cache"]}" stroke-width="2" '
                f'stroke-dasharray="6 5" marker-end="url(#arr)"/>')
    body.append(f'<path d="M 635,220 C 635,290 375,290 375,224" fill="none" stroke="#94a3b8" stroke-width="2" '
                f'stroke-dasharray="6 5" marker-end="url(#arr)"/>')
    body.append(t(612, 112, "HIT: about 50 ms, no model cost", 13, "bold", C["cache"]))
    body.append(t(505, 300, "MISS: about 2-6 s, then store the answer for next time", 13, "bold", "#475569"))
    body.append(f'<circle r="9" fill="{C["cache"]}"><animateMotion dur="8s" repeatCount="indefinite" '
                f'values="115,185;375,185;375,185;850,185;850,185;850,185" keyTimes="0;0.12;0.18;0.30;0.4;1"/>'
                f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.4;0.41;1" dur="8s" repeatCount="indefinite"/></circle>')
    body.append(f'<circle r="9" fill="{C["agent"]}" opacity="0"><animateMotion dur="8s" repeatCount="indefinite" '
                f'values="115,185;115,185;375,185;635,185;635,185;850,185;850,185" keyTimes="0;0.45;0.55;0.65;0.82;0.92;1"/>'
                f'<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;0.45;0.46;0.97;1" dur="8s" repeatCount="indefinite"/></circle>')
    body.append(t(w / 2, 350, "Teal dot = question already answered (cache hit). Blue dot = new question (cache miss).",
                  13, "normal", "#475569"))
    return svg_doc(w, h, "\n".join(body), "Semantic cache")


# ---------------------------------------------------------------------------
# 6. Model router: requests split into tiers by intent and risk.
# ---------------------------------------------------------------------------

def model_router():
    w, h = 960, 430
    tiers = [
        ("Small tier", "claude-haiku-5-5", "status, FAQs, classification", 0.50, C["data"], 130),
        ("Balanced tier", "claude-sonnet-5-5", "multi-step tool use", 0.45, C["agent"], 230),
        ("Frontier tier", "claude-fable-5-2", "hard reasoning, rare", 0.05, C["router"], 330),
    ]
    body = [arrow_defs(), t(w / 2, 40, "Model router: the right model for each request", 22, "bold"),
            t(w / 2, 66, "Most traffic is simple. Sending only hard cases to big models cuts cost by 40-60%.",
              14, "normal", "#475569")]
    body.append(box(40, 195, 150, 70, "Requests", "after guardrails", C["channel"]))
    body.append(box(260, 195, 170, 70, "Router", "intent + risk +\nconfidence", C["router"]))
    body.append(line(190, 230, 256, 230))
    for name, mid, what, share, color, y in tiers:
        body.append(box(560, y - 35, 230, 70, f"{name} ({int(share * 100)}%)", f"{mid}\n{what}", color))
        body.append(line(430, 230, 556, y))
    dur = 6
    for k in range(10):
        tier = 0 if k < 5 else (1 if k < 9 else 2)
        y = tiers[tier][5]
        begin = k * dur / 10
        body.append(f'<circle r="7" fill="{tiers[tier][4]}" opacity="0">'
                    f'<animateMotion dur="{dur / 2}s" begin="{begin}s" repeatCount="indefinite" '
                    f'values="115,230;345,230;675,{y}" keyTimes="0;0.5;1"/>'
                    f'<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.85;1" dur="{dur / 2}s" '
                    f'begin="{begin}s" repeatCount="indefinite"/></circle>')
    body.append(t(860, 135, "fast, cheap", 12, "normal", "#475569"))
    body.append(t(860, 235, "default worker", 12, "normal", "#475569"))
    body.append(t(860, 335, "slow, costly", 12, "normal", "#475569"))
    body.append(t(w / 2, 400, "Shares shown are an example mix. Each domain's scale-1m.md has its own.", 12, "normal", "#64748b"))
    return svg_doc(w, h, "\n".join(body), "Model router")


# ---------------------------------------------------------------------------
# 7. Fallback: the primary region fails, traffic shifts to the fallback.
# ---------------------------------------------------------------------------

def fallback():
    w, h = 960, 400
    body = [arrow_defs(), t(w / 2, 40, "Model gateway with fallback", 22, "bold"),
            t(w / 2, 66, "When the primary path errors or times out, the gateway retries on a second region or provider.",
              14, "normal", "#475569")]
    body.append(box(40, 165, 150, 70, "Agent", "needs a model call", C["agent"]))
    body.append(box(290, 165, 170, 70, "Model gateway", "retries, timeouts,\ncircuit breaker", C["edge"]))
    body.append(box(600, 105, 220, 70, "Primary", "region A", C["ok"]))
    body.append(box(600, 235, 220, 70, "Fallback", "region B or second provider", C["router"]))
    body.append(line(190, 200, 286, 200))
    body.append(line(460, 190, 596, 140))
    body.append(line(460, 210, 596, 270))
    dur = 10
    # healthy phase: dots go to primary. outage phase: primary turns red, dots go to fallback.
    body.append(f'<rect x="600" y="105" width="220" height="70" rx="12" fill="{C["bad"]}" fill-opacity="0.25" '
                f'stroke="{C["bad"]}" stroke-width="3" opacity="0"><animate attributeName="opacity" '
                f'values="0;0;1;1;0" keyTimes="0;0.45;0.47;0.95;1" dur="{dur}s" repeatCount="indefinite"/></rect>')
    body.append(f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;0.45;0.47;0.95;1" '
                f'dur="{dur}s" repeatCount="indefinite"/>' + t(710, 95, "outage: 5xx and timeouts", 13, "bold", C["bad"]) +
                t(375, 270, "circuit opens", 12, "bold", C["bad"]) + '</g>')
    for k in range(4):
        b = k * 1.1
        body.append(f'<circle r="7" fill="{C["ok"]}"><animateMotion dur="{dur}s" begin="{b}s" repeatCount="indefinite" '
                    f'values="115,200;375,200;710,140;710,140" keyTimes="0;0.1;0.2;1"/>'
                    f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.2;0.21;1" dur="{dur}s" begin="{b}s" repeatCount="indefinite"/></circle>')
        b2 = 5 + k * 1.1
        body.append(f'<circle r="7" fill="{C["router"]}" opacity="0"><animateMotion dur="{dur}s" begin="{b2}s" repeatCount="indefinite" '
                    f'values="115,200;375,200;710,270;710,270" keyTimes="0;0.1;0.2;1"/>'
                    f'<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.2;0.21;1" dur="{dur}s" begin="{b2}s" repeatCount="indefinite"/></circle>')
    body.append(t(w / 2, 350, "Green dots: normal traffic. Red box: primary outage. Violet dots: the same requests served by the fallback.",
                  13, "normal", "#475569"))
    return svg_doc(w, h, "\n".join(body), "Model gateway with fallback")


# ---------------------------------------------------------------------------
# 8. Human-in-the-loop levels.
# ---------------------------------------------------------------------------

def hitl_levels():
    w, h = 960, 470
    levels = [
        ("L0", "Read only", "show balance, flight status", "agent acts alone", C["data"]),
        ("L1", "Low-risk write", "book a slot, start a return", "agent acts, user notified", C["edge"]),
        ("L2", "User confirms", "rebook a flight, freeze a card", "user taps Confirm", C["agent"]),
        ("L3", "Staff approves", "refund over limit, claim payout", "staff member approves", C["human"]),
        ("L4", "Never the agent", "sign clinical note, file SAR", "human does it, agent drafts", C["bad"]),
    ]
    body = [t(w / 2, 40, "Human in the loop: approval levels L0 to L4", 22, "bold"),
            t(w / 2, 66, "The higher the risk, the more a person must do. Policy, not the model, picks the level.",
              14, "normal", "#475569")]
    for i, (lv, name, ex, who, color) in enumerate(levels):
        y = 95 + i * 70
        x = 60 + i * 50
        body.append(f'<rect x="{x}" y="{y}" width="{820 - i * 50}" height="58" rx="10" fill="{color}" fill-opacity="0.10" '
                    f'stroke="{color}" stroke-width="2">'
                    + (f'<animate attributeName="fill-opacity" values="0.10;0.30;0.10" dur="2.5s" repeatCount="indefinite"/>' if i >= 3 else "")
                    + '</rect>')
        body.append(t(x + 30, y + 36, lv, 20, "bold", color))
        body.append(t(x + 70, y + 25, name, 15, "bold", "#0f172a", "start"))
        body.append(t(x + 70, y + 45, "e.g. " + ex, 12.5, "normal", "#334155", "start"))
        body.append(t(x + 800 - i * 50 - 20, y + 36, who, 13, "bold", color, "end"))
    body.append(t(w / 2, 455, "Every level is logged. L3 and L4 always leave a named human decision in the audit trail.",
                  12.5, "normal", "#475569"))
    return svg_doc(w, h, "\n".join(body), "Human in the loop levels")


# ---------------------------------------------------------------------------
# 9. Scaling to 1M requests: animated bars (numbers from tools/capacity_calculator.py).
# ---------------------------------------------------------------------------

SCALE = [  # domain, peak RPS, pods, $/request
    ("Healthcare", 46, 21, 0.0464, C["data"]),
    ("Banking", 69, 17, 0.0222, C["edge"]),
    ("Airline", 231, 70, 0.0260, C["agent"]),
    ("E-commerce", 289, 53, 0.0135, C["tool"]),
    ("Insurance", 174, 105, 0.0647, C["human"]),
]


def scale_bars():
    w, h = 960, 480
    body = [t(w / 2, 40, "1 million requests a day: what each domain needs at peak", 22, "bold"),
            t(w / 2, 66, "Same daily volume, very different peaks. Size for the peak, not the average (11.6 req/s).",
              14, "normal", "#475569")]
    base_x, base_y, max_w = 180, 110, 460
    max_rps = max(s[1] for s in SCALE)
    for i, (name, rps, pods, cost, color) in enumerate(SCALE):
        y = base_y + i * 66
        bw = max_w * rps / max_rps
        body.append(t(base_x - 14, y + 26, name, 15, "bold", "#0f172a", "end"))
        body.append(f'<rect x="{base_x}" y="{y + 6}" width="0" height="30" rx="6" fill="{color}">'
                    f'<animate attributeName="width" values="0;{bw:.1f};{bw:.1f};0" keyTimes="0;0.25;0.92;1" dur="8s" '
                    f'begin="{i * 0.3}s" repeatCount="indefinite"/></rect>')
        body.append(f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;0.24;0.3;0.92;1" '
                    f'dur="8s" begin="{i * 0.3}s" repeatCount="indefinite"/>'
                    + t(base_x + bw + 10, y + 26, f"{rps} req/s peak", 13, "bold", color, "start")
                    + t(base_x + max_w + 130, y + 18, f"{pods} agent pods", 12.5, "normal", "#0f172a", "start")
                    + t(base_x + max_w + 130, y + 35, f"${cost:.4f} per request", 12.5, "normal", "#475569", "start")
                    + '</g>')
    body.append(f'<line x1="{base_x}" y1="{base_y}" x2="{base_x}" y2="{base_y + 5 * 66}" stroke="#94a3b8" stroke-width="2"/>')
    body.append(t(w / 2, 455, "Numbers come from tools/capacity_calculator.py. Change its inputs to size your own system.",
                  12.5, "normal", "#475569"))
    return svg_doc(w, h, "\n".join(body), "Scaling to 1M requests")


# ---------------------------------------------------------------------------
# 10. How the starter code maps to the architecture.
# ---------------------------------------------------------------------------

def code_map():
    w, h = 980, 470
    mods = [
        ("run.py / server.py", "CLI and HTTP entry", C["edge"], 40, 110),
        ("guardrails.py", "input + output checks", C["guard"], 280, 110),
        ("cache.py", "semantic cache", C["cache"], 520, 110),
        ("router.py", "intent and model tier", C["router"], 760, 110),
        ("agent.py", "tool loop, budgets,\nrefusals", C["agent"], 760, 250),
        ("tools.py", "registry, strict\nschemas, idempotency", C["tool"], 520, 250),
        ("policy.py + hitl.py", "limits and approvals\nL0 to L4", C["human"], 280, 250),
        ("audit.py", "JSON trace per step", C["obs"], 40, 250),
    ]
    body = [arrow_defs(), t(w / 2, 40, "Starter code: one file per architecture component", 22, "bold"),
            t(w / 2, 66, "implementations/agentcore. Each domain adds only its tools, data, policy rules and prompt.",
              14, "normal", "#475569")]
    for i, (name, sub, color, x, y) in enumerate(mods):
        body.append(box(x, y, 180, 80, name, sub, color, (16, i / 8, (i + 1) / 8)))
    body.append(line(220, 150, 276, 150))
    body.append(line(460, 150, 516, 150))
    body.append(line(700, 150, 756, 150))
    body.append(line(850, 190, 850, 246))
    body.append(line(760, 290, 704, 290))
    body.append(line(520, 290, 464, 290))
    body.append(line(280, 290, 224, 290))
    doms = ["healthcare", "banking", "airline", "ecommerce", "insurance"]
    for i, d in enumerate(doms):
        x = 60 + i * 180
        body.append(f'<rect x="{x}" y="380" width="160" height="44" rx="10" fill="#f8fafc" stroke="#cbd5e1"/>')
        body.append(t(x + 80, 407, f"domains/{d}", 13, "bold", "#334155"))
    body.append(t(w / 2, 372, "plug in", 12, "normal", "#64748b"))
    return svg_doc(w, h, "\n".join(body), "Starter code map")


# ---------------------------------------------------------------------------
# Story data: the shared request lifecycle and one story per domain.
# ---------------------------------------------------------------------------

def S(label, sub, color, caption):
    return dict(label=label, sub=sub, color=C[color], caption=caption)


LIFECYCLE = [
    S("Channel", "web, app, voice", "channel", "A user sends a message from the app."),
    S("API gateway", "login, rate limits", "edge", "Gateway checks who they are and how often they call."),
    S("Input guardrails", "PII, injection", "guard", "Personal data is masked and injection attempts are blocked."),
    S("Semantic cache", "FAQ answers", "cache", "Not a known FAQ, so the cache misses and we go on."),
    S("Router", "intent, model tier", "router", "Router picks the intent and the cheapest model that can do it."),
    S("Orchestrator", "agent loop", "agent", "The agent plans steps and calls tools in a loop."),
    S("Tool gateway", "policy, idempotency", "tool", "Every tool call is checked against policy and logged."),
    S("Human approval", "only when risky", "human", "A risky step waits for a person to approve it."),
    S("Output guardrails", "grounding, PII", "guard", "The answer is checked for facts, leaks and tone."),
    S("Response + trace", "user, audit, evals", "obs", "The user gets the answer. The full trace goes to monitoring."),
]

DOMAINS = {
    "healthcare": ("Healthcare: a patient books a follow-up visit",
                   "Care-navigation agent with an emergency red-flag check that runs first", [
        S("Patient portal", "logged-in patient", "channel", "Maria asks: 'I need a follow-up with Dr. Lee next week.'"),
        S("Red-flag check", "rules run first", "guard", "Emergency words? None, so this is not urgent care."),
        S("PHI guardrails", "tag and mask", "guard", "Her name and record number are tagged as PHI and masked in logs."),
        S("Router", "intent: scheduling", "router", "Router sends a scheduling intent to the balanced model."),
        S("Navigation agent", "plans the booking", "agent", "The agent plans: check coverage, find slots, book."),
        S("Eligibility tool", "X12 270/271", "tool", "Insurance is active for this visit type."),
        S("Scheduling tool", "find + hold slot", "tool", "Three slots found; Maria picks Tuesday 10:30."),
        S("Patient confirms", "L2 approval", "human", "Maria taps Confirm, so the booking is made."),
        S("Output check", "no medical advice", "guard", "Reply is checked: no diagnosis, prep steps cited."),
        S("Confirmation", "SMS + trace", "obs", "Maria gets the confirmation; the trace is audited."),
    ]),
    "banking": ("Banking: a customer sends money to a new payee",
                "The payments agent only collects intent. Deterministic systems move the money.", [
        S("Mobile app", "device bound", "channel", "Ahmed asks: 'Send 2,000 to my landlord, new account.'"),
        S("Fraud risk score", "device, velocity", "guard", "Session risk is low, but a new payee is a known scam pattern."),
        S("Tokenize", "account numbers", "guard", "Account numbers are swapped for tokens before the model sees them."),
        S("Router", "intent: payment", "router", "Router sends the payment intent to the payments agent."),
        S("Payments agent", "collects intent", "agent", "The agent fills a payment intent: amount, payee, reference."),
        S("Scam warning", "policy rule", "tool", "Policy adds a scam warning for first payments to new payees."),
        S("Payment engine", "limits, sanctions", "tool", "Limits and sanctions screening pass in the payment engine."),
        S("Strong auth", "passkey / push", "human", "Ahmed approves with his passkey (SCA). The agent never can."),
        S("Output check", "no full numbers", "guard", "The receipt shows only the last 4 digits."),
        S("Receipt", "audit trail", "obs", "Payment sent; every step is in the audit log."),
    ]),
    "airline": ("Airline: a cancelled flight is rebooked during a storm",
                "Disruption mode: a waiting room protects core systems while options are precomputed", [
        S("App / WhatsApp", "booking ref login", "channel", "Flight cancelled. Priya asks: 'Get me to Boston tonight.'"),
        S("Waiting room", "IROPS admission", "edge", "During a storm, traffic is queued fairly to protect PNR systems."),
        S("Input guardrails", "passport tokens", "guard", "Passport and payment data are tokenized."),
        S("Router", "disruption context", "router", "Router sees the cancellation event and picks rebooking."),
        S("Rebooking agent", "uses options", "agent", "The agent reads options the optimizer already computed."),
        S("Inventory hold", "seat held 10 min", "tool", "The best seat on the 19:40 is held for 10 minutes."),
        S("Compensation rules", "EU261 / DOT", "tool", "Rules engine, not the model, decides the voucher amount."),
        S("Passenger confirms", "L2 approval", "human", "Priya accepts the new flight with one tap."),
        S("Ticket reissue", "idempotent", "tool", "The ticket is reissued once, even if the call is retried."),
        S("New boarding pass", "notify + trace", "obs", "She gets the boarding pass; ops sees the trace."),
    ]),
    "ecommerce": ("E-commerce: a shopper returns damaged headphones",
                  "Refunds follow a policy engine with an abuse score. Big refunds need staff approval.", [
        S("Website chat", "logged-in shopper", "channel", "Leo writes: 'My headphones arrived broken, I want a refund.'"),
        S("Bot and abuse", "WAF, rate limits", "edge", "Bot checks and per-user limits stop refund-abuse scripts."),
        S("Input guardrails", "injection check", "guard", "Text in a product review that tries to give orders is ignored."),
        S("Router", "intent: return", "router", "Router sends the return intent to the order-support agent."),
        S("Order agent", "finds the order", "agent", "The agent finds the order and checks it is within 30 days."),
        S("Returns policy", "abuse score", "tool", "Policy engine says: refund allowed, abuse score low."),
        S("Refund limit", "auto under $200", "tool", "$149 is under the auto-refund limit, so no staff step needed."),
        S("Shopper confirms", "L2 approval", "human", "Leo confirms the return label and the refund."),
        S("Output check", "grounded in policy", "guard", "Reply cites the real return policy, no made-up promises."),
        S("Label + refund", "email + trace", "obs", "Return label emailed; refund issued; trace stored."),
    ]),
    "insurance": ("Insurance: a driver reports a car accident (FNOL)",
                  "Intake is automated. Coverage decisions and payments stay with licensed adjusters.", [
        S("Mobile app", "photos, location", "channel", "Sam uploads photos: 'Someone hit my car at a junction.'"),
        S("CAT admission", "surge control", "edge", "After a storm, intake is queued so core systems stay up."),
        S("Upload scan", "malware, PII", "guard", "Photos are scanned; licence numbers are masked."),
        S("Router", "intent: new claim", "router", "Router sends a new-claim intent to the FNOL agent."),
        S("FNOL agent", "guided intake", "agent", "The agent asks only the missing questions and fills the claim."),
        S("Vision workers", "damage estimate", "tool", "Photos go to async workers that estimate damage."),
        S("Triage + fraud", "rules, score", "tool", "Rules set severity; a fraud model scores the claim."),
        S("Adjuster decides", "L3 approval", "human", "A licensed adjuster approves coverage and payment."),
        S("Letter check", "plain language", "guard", "The decision letter is checked for accuracy and fairness."),
        S("Claim opened", "tow booked + trace", "obs", "Sam gets a claim number and a tow truck; all is audited."),
    ]),
}


# ---------------------------------------------------------------------------
# 11. Production readiness: sign-in, rate limits, deployment, growth.
# ---------------------------------------------------------------------------

AUTH_FLOW = [
    S("User opens app", "not signed in", "channel", "Priya opens the app. It has no token yet, so it sends her to sign in."),
    S("Identity provider", "SSO + MFA", "edge", "She signs in once with SSO (Entra ID, Okta, Auth0...) and MFA."),
    S("Auth code + PKCE", "back to the app", "edge", "The app gets a one-time code and swaps it, with its PKCE proof, for tokens."),
    S("Tokens", "ID, access, refresh", "data", "ID token = who she is (app only). Access token = what the app may call, 10 min."),
    S("API gateway", "checks the JWT", "edge", "Gateway checks signature (JWKS), issuer, audience, expiry and scope."),
    S("Agent pod", "checks it again", "agent", "The pod checks the token too and reads her user id from 'sub'."),
    S("Token exchange", "RFC 8693", "tool", "For a tool call, the agent swaps her token for a narrow one: one API, 5 minutes."),
    S("Tool API", "her rights only", "tool", "The tool API sees Priya, not a super-user, so she only reaches her own data."),
    S("Refresh", "rotated", "data", "When the access token expires, the app uses the refresh token, which is replaced each time."),
    S("Audit", "user + agent", "obs", "Every step is logged with her id and the agent's id, so you can prove who did what."),
]

RATE_FLOW = [
    S("Edge / WAF", "per IP, bots", "edge", "The CDN or WAF drops floods and bots by IP before they cost anything."),
    S("Per-user limit", "gateway + Redis", "edge", "Gateway allows each signed-in user N requests a minute, shared across pods."),
    S("Domain ceiling", "gateway total", "edge", "A ceiling for the whole domain keeps one surge from using the model quota."),
    S("Token bucket", "in each pod", "agent", "Inside the pod a token bucket smooths bursts. Over it: 429 + Retry-After."),
    S("Daily budget", "LLM tokens / user", "router", "Each user has a daily budget of model tokens. Spent: 429 until tomorrow."),
    S("In-flight cap", "chats per pod", "agent", "A pod serves at most 50 chats at once. Full: 503, and the gateway tries another pod."),
    S("Model provider", "RPM and TPM", "tool", "The provider has its own limits per minute. Retry its 429s with backoff."),
    S("Metrics", "429s, 503s, tokens", "obs", "Every refusal is counted, so you see who is limited and when to raise limits."),
]

DEPLOY_FLOW = [
    S("Pull request", "code + prompts", "channel", "A change to code, prompts or guardrails is opened as a pull request."),
    S("CI tests", "unit + evals", "guard", "Unit tests and every domain's eval cases run. A failed eval blocks the merge."),
    S("Docker build", "non-root, slim", "agent", "One small image is built, scanned for known vulnerabilities, and signed."),
    S("Registry", "versioned tag", "data", "The image is pushed with a tag that matches the commit."),
    S("GitOps", "Argo CD / Flux", "router", "A commit changes the tag in the overlay. Argo CD or Flux applies it."),
    S("Canary", "5% of traffic", "tool", "New pods take 5% of chats first while error rate and eval scores are watched."),
    S("Rollout", "zero downtime", "agent", "If healthy, pods are replaced one batch at a time. Old pods drain open chats."),
    S("Autoscale", "HPA on chats", "edge", "The HPA adds pods when each pod has more than 33 chats in flight."),
    S("Observe", "metrics, traces", "obs", "Dashboards and alerts watch latency, errors, cost and guardrail hits."),
    S("Roll back", "one commit", "human", "If something is wrong, revert the commit and the old version comes back."),
]

GROWTH = [  # domain, pods at peak for 1M, 2M, 5M requests a day (tools/capacity_calculator.py --growth)
    ("Healthcare", (21, 42, 105), C["data"]),
    ("Banking", (17, 34, 84), C["edge"]),
    ("Airline", (70, 139, 348), C["agent"]),
    ("E-commerce", (53, 105, 261), C["tool"]),
    ("Insurance", (105, 209, 521), C["human"]),
]


def scale_growth():
    w, h = 980, 590
    body = [t(w / 2, 40, "Growing from 1M to 2M to 5M requests a day", 22, "bold"),
            t(w / 2, 66, "Agent pods needed at peak. Pods grow in a straight line; quotas, Redis, databases and cost do not.",
              14, "normal", "#475569")]
    base_x, base_y, max_w = 170, 100, 560
    top = max(max(v) for _, v, _ in GROWTH)
    labels = ("1M", "2M", "5M")
    shades = (0.45, 0.7, 1.0)
    for i, (name, vals, color) in enumerate(GROWTH):
        y = base_y + i * 84
        body.append(t(base_x - 14, y + 40, name, 15, "bold", "#0f172a", "end"))
        for j, v in enumerate(vals):
            bw = max(4, max_w * v / top)
            yy = y + j * 22
            start = j * 0.18
            body.append(f'<rect x="{base_x}" y="{yy}" width="0" height="18" rx="4" fill="{color}" fill-opacity="{shades[j]}">'
                        f'<animate attributeName="width" values="0;0;{bw:.1f};{bw:.1f};0" '
                        f'keyTimes="0;{start:.2f};{start + 0.15:.2f};0.92;1" dur="9s" repeatCount="indefinite"/></rect>')
            body.append(f'<g opacity="0"><animate attributeName="opacity" values="0;0;1;1;0" '
                        f'keyTimes="0;{start + 0.14:.2f};{start + 0.17:.2f};0.92;1" dur="9s" repeatCount="indefinite"/>'
                        + t(base_x + bw + 8, yy + 14, f"{labels[j]}: {v} pods", 12.5, "bold", "#0f172a", "start")
                        + '</g>')
    body.append(f'<line x1="{base_x}" y1="{base_y - 6}" x2="{base_x}" y2="{base_y + 5 * 84 - 10}" stroke="#94a3b8" stroke-width="2"/>')
    notes = ["At 2M: raise the model provider quota, cluster Redis, add prompt caching and cheaper-model routing.",
             "At 5M: two or more regions, cells per tenant group, a second model platform for failover."]
    for k, n in enumerate(notes):
        body.append(t(w / 2, 540 + k * 20, n, 12.5, "normal", "#475569"))
    return svg_doc(w, h, "\n".join(body), "Growing from 1M to 5M requests")


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    files = {
        "request-lifecycle.svg": story_flow("The life of one request",
                                            "Follow one message through every layer of a production agentic system",
                                            LIFECYCLE),
        "agent-loop.svg": agent_loop(),
        "prototype-to-production.svg": staircase(),
        "guardrail-layers.svg": guardrail_layers(),
        "semantic-cache.svg": semantic_cache(),
        "model-router.svg": model_router(),
        "fallback.svg": fallback(),
        "hitl-levels.svg": hitl_levels(),
        "scale-1m.svg": scale_bars(),
        "code-map.svg": code_map(),
        "auth-flow.svg": story_flow("Sign-in and tokens, step by step",
                                    "OIDC single sign-on, then OAuth 2.0 tokens checked at the gateway and in the pod",
                                    AUTH_FLOW),
        "rate-limit-layers.svg": story_flow("Rate limits and token budgets, layer by layer",
                                            "Each layer protects the one behind it. A request must pass all of them.",
                                            RATE_FLOW, per_row=4),
        "deploy-pipeline.svg": story_flow("From pull request to production",
                                          "Docker, Kubernetes and GitOps with tests, canary and one-step rollback",
                                          DEPLOY_FLOW),
        "scale-growth.svg": scale_growth(),
    }
    for key, (title, sub, stages) in DOMAINS.items():
        files[f"{key}-flow.svg"] = story_flow(title, sub, stages)
    for name, content in files.items():
        with open(os.path.join(OUT_DIR, name), "w", encoding="utf-8") as f:
            f.write(content)
        print("wrote", os.path.join("assets", name))


if __name__ == "__main__":
    main()
