#!/usr/bin/env python3
"""
Generate the animated SVG pictures for the Self-Improving Agents module
(self-improving-agents/assets/).

No third-party dependencies. Run from the repository root:

    python3 self-improving-agents/tools/gen_visuals.py

It reuses the drawing helpers and colour palette from tools/gen_visuals.py and
tools/gen_course_visuals.py (read-only), and the same small chart helpers as the
Machine Learning Foundations module, so these pictures match the rest of the
repository. Every number on a picture is computed from the lab engine in
self-improving-agents/labs/sia, so a picture changes when you change the data.
"""

from __future__ import annotations

import math
import os
import sys
import textwrap

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.dirname(MODULE)
OUT_DIR = os.path.join(MODULE, "assets")
LABS = os.path.join(MODULE, "labs")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, LABS)

from gen_visuals import C, story_flow, svg_doc, t  # noqa: E402
from gen_course_visuals import GREY, INK, MUTED, appear, arrow_defs  # noqa: E402

from sia import budget, evolve, horizon, memory, repair, sampling, search, select, verify  # noqa: E402
from sia.data import (CHAT, GENOME_START, LONG_TASKS, PAIRWISE, REWARD, STEPS, TASKS, TREE,  # noqa: E402
                      VERIFIERS)

W, H = 960, 560          # one idea per picture: 16:9, readable on a projector
DUR = 10                 # seconds per animation cycle
GRID = "#e2e8f0"
PANEL_BG = "#f8fafc"
HALO = 'stroke="#ffffff" stroke-width="5" stroke-linejoin="round"'
IDEA_COLOR = [C["cache"], C["edge"], C["router"], C["guard"], C["agent"], C["human"], C["data"], "#b45309", C["obs"]]


# ---------------------------------------------------------------------------
# Small drawing helpers
# ---------------------------------------------------------------------------

class Panel:
    """A chart area: maps data coordinates (xr, yr) to pixels inside (x, y, w, h)."""

    def __init__(self, x, y, w, h, xr, yr, small=False):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.xr, self.yr = xr, yr
        self.small = small

    def px(self, v):
        return self.x + (v - self.xr[0]) / (self.xr[1] - self.xr[0]) * self.w

    def py(self, v):
        return self.y + self.h - (v - self.yr[0]) / (self.yr[1] - self.yr[0]) * self.h

    def pt(self, x, y):
        return self.px(x), self.py(y)

    def fs(self, size):
        """Font size: smaller on the poster."""
        return max(9, round(size * 0.72)) if self.small else size

    def axes(self, xticks=(), yticks=(), xlabel="", ylabel="", fmt="{:g}"):
        out = [f'<rect x="{self.x}" y="{self.y}" width="{self.w}" height="{self.h}" fill="#ffffff" stroke="{GRID}"/>']
        for v in xticks:
            x = self.px(v)
            out.append(f'<line x1="{x:.1f}" y1="{self.y}" x2="{x:.1f}" y2="{self.y + self.h}" stroke="{GRID}"/>')
            if not self.small:
                out.append(t(x, self.y + self.h + 18, fmt.format(v), 12, "normal", GREY))
        for v in yticks:
            y = self.py(v)
            out.append(f'<line x1="{self.x}" y1="{y:.1f}" x2="{self.x + self.w}" y2="{y:.1f}" stroke="{GRID}"/>')
            if not self.small:
                out.append(t(self.x - 8, y + 4, fmt.format(v), 12, "normal", GREY, "end"))
        if xlabel and not self.small:
            out.append(t(self.x + self.w / 2, self.y + self.h + 38, xlabel, 13, "normal", MUTED))
        if ylabel and not self.small:
            out.append(t(self.x - 44, self.y + self.h / 2, ylabel, 13, "normal", MUTED, "middle",
                         f'transform="rotate(-90 {self.x - 44} {self.y + self.h / 2})"'))
        return "\n".join(out)

    def polyline(self, pts, color, width=3, dashed=False, opacity=1.0):
        d = " ".join(f"{self.px(x):.1f},{self.py(y):.1f}" for x, y in pts)
        dash = ' stroke-dasharray="6 5"' if dashed else ""
        return (f'<polyline points="{d}" fill="none" stroke="{color}" stroke-width="{width}"{dash} '
                f'stroke-linejoin="round" stroke-linecap="round" opacity="{opacity}"/>')

    def path_d(self, pts):
        return "M" + " L".join(f"{self.px(x):.1f},{self.py(y):.1f}" for x, y in pts)


def minus(text):
    """Use a real minus sign in numbers shown on pictures."""
    return text.replace("-", "\u2212")


def lt(x, y, s, size, weight, fill, anchor="middle"):
    """A chart label with a white halo, so it stays readable over lines and points.
    The halo is a white-stroked copy drawn first, which every SVG renderer shows the same way."""
    return t(x, y, s, size, weight, "#ffffff", anchor, HALO) + t(x, y, s, size, weight, fill, anchor)


def path_length(points_px):
    return sum(math.dist(a, b) for a, b in zip(points_px, points_px[1:]))


def dot(x, y, r, color, a=None, stroke="#ffffff"):
    anim = appear(a, DUR) if a is not None else ""
    op = ' opacity="0"' if a is not None else ""
    return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}" stroke="{stroke}" stroke-width="1.5"{op}>'
            f'{anim}</circle>')


def seg(x1, y1, x2, y2, color, width=2, dashed=False, a=None, arrow=False):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = ' marker-end="url(#arr)"' if arrow else ""
    op = ' opacity="0"' if a is not None else ""
    anim = appear(a, DUR) if a is not None else ""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
            f'stroke-width="{width}"{dash}{mark}{op}>{anim}</line>')


def later(content, a):
    """Show content from fraction a of the cycle."""
    return f'<g opacity="0">{appear(a, DUR)}{content}</g>'


def arrow_marker(color, mid):
    return (f'<marker id="{mid}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
            f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>')


def vector(p, x0, y0, x1, y1, color, mid, a=None, width=4):
    """An arrow from (x0, y0) to (x1, y1) in data coordinates that draws itself."""
    (ax, ay), (bx, by) = p.pt(x0, y0), p.pt(x1, y1)
    length = math.dist((ax, ay), (bx, by))
    if a is None:
        return (f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{color}" '
                f'stroke-width="{width}" marker-end="url(#{mid})"/>')
    return (f'<g opacity="0">{appear(a, DUR)}<path d="M{ax:.1f},{ay:.1f} L{bx:.1f},{by:.1f}" stroke="{color}" '
            f'stroke-width="{width}" fill="none" marker-end="url(#{mid})" stroke-dasharray="{length:.1f}" '
            f'stroke-dashoffset="{length:.1f}"><animate attributeName="stroke-dashoffset" '
            f'values="{length:.1f};{length:.1f};0;0;{length:.1f}" keyTimes="0;{a:.3f};{a + 0.08:.3f};0.94;1" '
            f'dur="{DUR}s" repeatCount="indefinite"/></path></g>')


def hbars(x, y, w, rows, top, color_of, label_w=150, bar_h=20, gap=8, timing=(0.1, 0.06), fmt="{:.2f}", size=12,
          limit=None):
    """Horizontal bars that grow in turn. rows: [(label, value, key)]; timing = (first start, delay per bar);
    limit = (value, label) draws a dashed line."""
    a0, step = timing
    out = []
    bw = w - label_w - 46
    for i, (label, value, key) in enumerate(rows):
        yy = y + i * (bar_h + gap)
        a = a0 + i * step
        full = max(0.0, value) / top * bw
        out.extend([
            t(x + label_w - 8, yy + bar_h * 0.7, label, size, "normal", INK, "end"),
            f'<rect x="{x + label_w}" y="{yy}" width="{bw}" height="{bar_h}" rx="4" fill="{GRID}" opacity="0.5"/>',
            f'<rect x="{x + label_w}" y="{yy}" width="0" height="{bar_h}" rx="4" fill="{color_of(key)}" '
            f'fill-opacity="0.85"><animate attributeName="width" values="0;0;{full:.1f};{full:.1f};0" '
            f'keyTimes="0;{a:.3f};{a + 0.08:.3f};0.94;1" dur="{DUR}s" repeatCount="indefinite"/></rect>',
            later(t(x + label_w + bw + 6, yy + bar_h * 0.7, fmt.format(value), size, "bold", INK, "start"),
                  a + 0.08),
        ])
    if limit is not None:
        limit, limit_label = limit
        lx = x + label_w + limit / top * bw
        y2 = y + len(rows) * (bar_h + gap) - gap + 4
        out.extend([
            f'<line x1="{lx:.1f}" y1="{y - 6}" x2="{lx:.1f}" y2="{y2}" stroke="{C["bad"]}" '
            f'stroke-width="2" stroke-dasharray="5 4"/>',
            t(lx, y - 10, limit_label, 11, "bold", C["bad"]),
        ])
    return "\n".join(out)


def short(text, n):
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def side_panel(x, y, w, h, heading, color):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{PANEL_BG}" stroke="{GRID}"/>'
            f'<rect x="{x}" y="{y}" width="6" height="{h}" rx="3" fill="{color}"/>'
            + t(x + 22, y + 30, heading, 15, "bold", color, "start"))


def para(x, y, text, width_chars, size=13, color=INK, weight="normal", leading=1.35, anchor="start"):
    lines = textwrap.wrap(text, width_chars)
    return "\n".join(t(x, y + i * size * leading, ln, size, weight, color, anchor) for i, ln in enumerate(lines))


def header(n, name, formula, color):
    return "\n".join([
        f'<circle cx="52" cy="44" r="18" fill="{color}"/>', t(52, 50, str(n), 17, "bold", "#ffffff"),
        t(80, 51, name, 24, "bold", INK, "start"),
        t(W - 40, 51, formula, 18, "normal", MUTED, "end"),
    ])


def footer(text):
    return t(W / 2, H - 16, text, 13, "normal", MUTED)


def picture(n, name, formula, chart, side, foot, mids=()):
    color = IDEA_COLOR[n - 1]
    defs = "<defs>" + "".join(arrow_marker(c, m) for m, c in mids) + "</defs>"
    body = [arrow_defs(), defs, header(n, name, formula, color), chart, side, footer(foot)]
    return svg_doc(W, H, "\n".join(body), f"{n}. {name}: {formula}")


def grow_line(p, pts, color, a, width=3, dashed=False):
    """A polyline in data coordinates that draws itself from fraction a of the cycle."""
    px = [p.pt(x, y) for x, y in pts]
    length = path_length(px)
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in px)
    dash = f"{length:.1f}"
    extra = ' stroke-dasharray="6 5"' if dashed else ""
    if dashed:  # a dashed line cannot also use the dash trick: fade it in instead
        return later(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}"{extra} '
                     f'stroke-linejoin="round"/>', a)
    return (f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" '
            f'stroke-linecap="round" stroke-dasharray="{dash}" stroke-dashoffset="{dash}">'
            f'<animate attributeName="stroke-dashoffset" values="{dash};{dash};0;0;{dash}" '
            f'keyTimes="0;{a:.3f};{a + 0.22:.3f};0.94;1" dur="{DUR}s" repeatCount="indefinite"/></path>')


def legend(x, y, items, size=12):
    out = []
    for i, (label, color) in enumerate(items):
        yy = y + i * 20
        out.extend([f'<rect x="{x}" y="{yy - 10}" width="14" height="10" rx="2" fill="{color}"/>',
                    t(x + 20, yy, label, size, "normal", INK, "start")])
    return "\n".join(out)


# ---------------------------------------------------------------------------
# 1. Repeated sampling
# ---------------------------------------------------------------------------

P_SHOWN = [(0.55, C["data"]), (0.25, C["agent"]), (0.10, C["tool"]), (0.04, C["guard"])]


def coverage_picture():
    p = Panel(90, 100, 450, 360, (0, 6), (0, 1))
    out = [p.axes((), [0, 0.25, 0.5, 0.75, 1.0], "attempts k (doubling)", "coverage", "{:g}")]
    for i in range(7):
        out.append(f'<line x1="{p.px(i):.1f}" y1="{p.y}" x2="{p.px(i):.1f}" y2="{p.y + p.h}" stroke="{GRID}"/>')
        out.append(t(p.px(i), p.y + p.h + 18, str(2 ** i), 12, "normal", GREY))
    for i, (pr, color) in enumerate(P_SHOWN):
        pts = [(j / 4, sampling.coverage(pr, 2 ** (j / 4))) for j in range(25)]
        out.append(grow_line(p, pts, color, 0.05 + i * 0.12))
    out.append(f'<rect x="{p.px(4.35):.1f}" y="{p.py(0.33):.1f}" width="{p.px(5.95) - p.px(4.35):.1f}" '
               f'height="{p.py(0.02) - p.py(0.33):.1f}" rx="8" fill="#ffffff" stroke="{GRID}"/>')
    out.append(t(p.px(4.5), p.py(0.33) + 18, "one attempt right", 12, "bold", INK, "start"))
    out.append(legend(p.px(4.5), p.py(0.33) + 38, [(f"p = {pr}", color) for pr, color in P_SHOWN]))
    side_x, side_y, sw, sh = 590, 96, 330, 400
    rows = [(f"{tk['id']} {tk['level']}", sampling.samples_needed(tk["p"], 0.9), tk["p"]) for tk in TASKS]
    side = [side_panel(side_x, side_y, sw, sh, "In an agent: retries and parallel tries", C["agent"]),
            para(side_x + 22, side_y + 56, "Attempts each task needs before at least one is right 90% of the time.", 40, 12, MUTED),
            hbars(side_x + 14, side_y + 100, sw - 20, rows, 60,
                  lambda pr: C["guard"] if pr < 0.05 else C["tool"] if pr < 0.2 else C["agent"],
                  label_w=110, bar_h=20, gap=10, timing=(0.6, 0.03), fmt="{:.0f}"),
            para(side_x + 22, side_y + sh - 44, "Coverage is not what you ship: you still have to pick the right attempt.", 40, 12, INK)]
    return picture(1, "Repeated sampling", "coverage@k = 1 − (1 − p)^k", "\n".join(out), "\n".join(side),
                   "Each extra attempt removes the same share of the chance that is left: fast at first, then slow.")


# ---------------------------------------------------------------------------
# 2. Choosing the answer
# ---------------------------------------------------------------------------

def selection_picture():
    shown = [tk for tk in TASKS if tk["id"] in ("T1", "T4", "T7", "T8")]
    out = [t(300, 112, "64 attempts per task, 300 runs each", 14, "bold", INK)]
    colors = {"coverage": "#94a3b8", "vote": C["guard"], "check": C["data"]}
    rows = []
    for tk in shown:
        r = select.selection_rates(tk, 64, VERIFIERS["unit tests"], trials=150)
        for key, label in (("coverage", "some attempt right"), ("vote", "majority vote"), ("check", "vote among passing")):
            rows.append((f"{tk['id']} {label}", r[key], key))
    out.append(hbars(40, 134, 520, rows, 1.0, lambda k: colors[k], label_w=210, bar_h=17, gap=10,
                     timing=(0.05, 0.035), fmt="{:.2f}", size=12))
    side_x, side_y, sw, sh = 600, 96, 320, 400
    side = [side_panel(side_x, side_y, sw, sh, "The generation-verification gap", C["data"]),
            para(side_x + 22, side_y + 58, "A right answer is often there. Picking it is the hard part.", 38, 13, INK),
            para(side_x + 22, side_y + 112, "T7: most wrong attempts make the same mistake, so the vote picks it every time.", 38, 12, MUTED),
            para(side_x + 22, side_y + 176, "Unit tests (pass 90% of right answers, 5% of wrong ones) recover most of it.", 38, 12, MUTED),
            para(side_x + 22, side_y + 240, "T8: so few attempts are right that the tests' 5% false passes win the vote: the check sets the ceiling.", 38, 12, MUTED),
            legend(side_x + 22, side_y + 330, [("some attempt right (coverage)", colors["coverage"]),
                                               ("majority vote", colors["vote"]), ("vote among passing", colors["check"])])]
    return picture(2, "Choosing the answer", "pick = vote among the attempts that pass a check", "\n".join(out), "\n".join(side),
                   "Majority vote fails on a popular mistake. A strict check closes most of the gap; a loose one barely helps.")


# ---------------------------------------------------------------------------
# 3. Weak verifiers
# ---------------------------------------------------------------------------

def verifier_picture():
    results = [("start (prior)", None), ("unit tests", True), ("type check", True), ("LLM judge", False), ("reward model", True)]
    z, rows = verify.log_odds(0.3), []
    for name, ok in results:
        if ok is not None:
            v = VERIFIERS[name]
            z += verify.weight(v["tpr"], v["fpr"], ok)
        label = name if ok is None else f"{name}: {'pass' if ok else 'FAIL'}"
        rows.append((label, verify.prob(z), ok))
    out = [t(300, 112, "One candidate answer, four weak checks", 14, "bold", INK),
           hbars(40, 140, 520, rows, 1.0, lambda ok: "#94a3b8" if ok is None else C["data"] if ok else C["guard"],
                 label_w=190, bar_h=26, gap=16, timing=(0.05, 0.08), fmt="{:.0%}", size=13),
           para(60, 380, "Each result adds log(tpr / fpr) if it passes, log((1 − tpr) / (1 − fpr)) if it fails. "
                "The type check passes almost everything, so its pass adds little. The LLM judge's fail "
                "lowers the belief but does not overturn two strong passes.", 70, 13, MUTED)]
    side_x, side_y, sw, sh = 600, 96, 320, 400
    bad = verify.first_bad_step([s for _, s in STEPS], 0.5)
    side = [side_panel(side_x, side_y, sw, sh, "Check the steps, not just the end", C["human"])]
    for i, (text, score) in enumerate(STEPS):
        yy = side_y + 66 + i * 50
        color = C["guard"] if i == bad else C["data"]
        side.append(later(f'<rect x="{side_x + 18}" y="{yy - 16}" width="{sw - 36}" height="40" rx="8" '
                          f'fill="{color}" fill-opacity="{0.16 if i == bad else 0.06}" stroke="{color}"/>'
                          + t(side_x + 30, yy, f"{i + 1}. {short(text, 44)}", 11, "normal", INK, "start")
                          + t(side_x + sw - 30, yy + 16, f"step score {score:.2f}", 11, "bold", color, "end"),
                          0.45 + i * 0.06))
    return picture(3, "Weak verifiers", "log-odds += log(TPR / FPR) per passed check", "\n".join(out), "\n".join(side),
                   "Weigh each check by how much it knows. A process check finds the first wrong step that an outcome check misses.")


# ---------------------------------------------------------------------------
# 4. Learning from feedback
# ---------------------------------------------------------------------------

def feedback_picture():
    p = Panel(90, 110, 440, 340, (0, 6), (0, 1))
    out = [p.axes(range(0, 7), [0, 0.25, 0.5, 0.75, 1.0], "repair rounds r", "P(fixed by round r)")]
    fb = [(r, repair.success_after(0.25, 0.35, r)) for r in range(7)]
    blind = [(r, repair.success_after(0.25, 0.25, r)) for r in range(7)]
    out.extend([grow_line(p, blind, "#94a3b8", 0.05), grow_line(p, fb, C["agent"], 0.2)])
    out.extend(dot(*p.pt(x, y), 5, C["agent"], 0.2 + 0.03 * x) for x, y in fb)
    out.extend([later(lt(p.px(0.2), p.py(0.9), "with the error message (q = 0.35)", 13, "bold", C["agent"], "start"), 0.4),
                later(lt(p.px(3.1), p.py(0.55), "blind retry (q = p₀ = 0.25)", 13, "bold", GREY, "start"), 0.3)])
    side_x, side_y, sw, sh = 590, 96, 330, 400
    trace = [("Thought", "write a fix", INK), ("Action", "run_tests()", C["tool"]),
             ("Observe", "FAILED: expected 07:10, got 10:10", C["guard"]),
             ("Thought", "tests expect UTC; fix the parser", INK), ("Action", "run_tests()", C["tool"]),
             ("Observe", "all tests pass", C["data"])]
    side = [side_panel(side_x, side_y, sw, sh, "A repair loop (ReAct)", C["agent"])]
    for i, (kind, text, color) in enumerate(trace):
        yy = side_y + 72 + i * 44
        side.append(later(t(side_x + 24, yy, kind, 13, "bold", color, "start")
                          + t(side_x + 100, yy, text, 12, "normal", INK, "start"), 0.5 + i * 0.06))
    side.append(para(side_x + 22, side_y + sh - 46, "Cap the rounds. Send 'gave up' to a person.", 40, 12, MUTED))
    return picture(4, "Learning from feedback", "P(fixed by r) = 1 − (1 − p₀)(1 − q)^r", "\n".join(out), "\n".join(side),
                   "Execution feedback is worth it when a repair with the error (q) beats a fresh try (p₀).")


# ---------------------------------------------------------------------------
# 5. Planning as search
# ---------------------------------------------------------------------------

def tree_layout():
    """x, y for every node: leaves spread evenly, parents centred over their children."""
    pos, leaves = {}, []

    def walk(node, depth):
        kids = [c for c, _ in TREE.get(node, [])]
        if not kids:
            leaves.append(node)
            pos[node] = (len(leaves) - 1, depth)
            return
        for c in kids:
            walk(c, depth + 1)
        pos[node] = (sum(pos[c][0] for c in kids) / len(kids), depth)

    walk("start", 0)
    return pos, len(leaves)


def search_picture():
    pos, n = tree_layout()
    x0, w, y0, dy = 40, 880, 110, 92
    xy = {k: (x0 + (v[0] + 0.5) * w / n, y0 + v[1] * dy) for k, v in pos.items()}
    est = {c: e for kids in TREE.values() for c, e in kids}
    greedy, _ = search.greedy(TREE, "start")
    beam, _ = search.beam(TREE, "start", 2, REWARD)
    out = []
    for parent, kids in TREE.items():
        for c, _ in kids:
            out.append(seg(*xy[parent], *xy[c], "#cbd5e1", 2))
    for path, color, a in ((greedy, C["guard"], 0.12), (beam, C["data"], 0.45)):
        for u, v in zip(path, path[1:]):
            out.append(seg(*xy[u], *xy[v], color, 5, a=a))
    for node, (x, y) in xy.items():
        label = short(node, 20)
        sub = f"est {est[node]:.2f}" if node in est else ""
        if node in REWARD:
            sub = f"reward {REWARD[node]:.2f}"
        color = C["data"] if node == beam[-1] else C["guard"] if node in (greedy[-1], "disable TLS check") else C["agent"]
        out.append(f'<rect x="{x - 58:.1f}" y="{y - 20:.1f}" width="116" height="40" rx="9" fill="#ffffff" '
                   f'stroke="{color}" stroke-width="1.5"/>')
        out.append(t(x, y - 3, label, 11, "bold", INK))
        if sub:
            out.append(t(x, y + 13, sub, 11, "normal", color))
    out.extend([
        later(legend(60, 470, [("greedy: follows the best guess, reward 0.10", C["guard"])]), 0.12),
        later(legend(500, 470, [("beam, width 2: keeps two plans open, reward 1.00", C["data"])]), 0.45),
    ])
    return picture(5, "Planning as search", "keep the best w plans at every depth", "\n".join(out), "",
                   "A value model's guess picks where to look; a final check picks what to do. 'disable TLS check' scores high but fails it.")


# ---------------------------------------------------------------------------
# 6. Self-improvement loops
# ---------------------------------------------------------------------------

def improve_picture():
    hist = evolve.evolve(GENOME_START, evolve.lazy_judge)
    judge = [(i + 1, evolve.lazy_judge(g)) for i, g in enumerate(hist)]
    human = [(i + 1, evolve.true_quality(g)) for i, g in enumerate(hist)]
    p = Panel(90, 110, 440, 340, (1, len(hist)), (-1, 8))
    out = [p.axes(range(1, len(hist) + 1), range(0, 9, 2), "generation", "score"),
           grow_line(p, judge, C["router"], 0.05), grow_line(p, human, C["human"], 0.3),
           later(lt(p.px(6.2), p.py(6.2) - 12, "automatic judge (likes length)", 13, "bold", C["router"], "start"), 0.25),
           later(lt(p.px(6.2), p.py(1.67) - 12, "careful human score", 13, "bold", C["human"], "start"), 0.5)]
    side_x, side_y, sw, sh = 590, 96, 330, 400
    rows = [(name, evolve.star_round(0.3, v)["purity"], name) for name, v in VERIFIERS.items()]
    side = [side_panel(side_x, side_y, sw, sh, "Keep only checked work (STaR)", C["data"]),
            para(side_x + 22, side_y + 56, "400 worked examples, 30% right. Share of the kept examples that are really right:", 40, 12, MUTED),
            hbars(side_x + 14, side_y + 116, sw - 20, rows, 1.0, lambda n: C["data"] if n == "unit tests" else "#cbd5e1",
                  label_w=110, bar_h=22, gap=14, timing=(0.6, 0.05), fmt="{:.0%}"),
            para(side_x + 22, side_y + sh - 70, "A loop learns from what its check lets through. A loose check teaches mistakes.", 40, 12, INK)]
    return picture(6, "Self-improvement loops", "generate → evaluate → keep the best → repeat", "\n".join(out), "\n".join(side),
                   "The loop optimises whatever the evaluator rewards (Goodhart). Hold out a human-graded set it never sees.")


# ---------------------------------------------------------------------------
# 7. Memory for agents
# ---------------------------------------------------------------------------

def memory_picture():
    history, question = CHAT[:-1], CHAT[-1]
    kept, archived = memory.fit(history, 60)
    found = memory.recall(archived, question[1])
    out = []
    cx, ax, top, bw = 60, 480, 120, 400
    out.extend([t(cx + bw / 2 - 40, top - 14, "Working context (budget 60 tokens)", 14, "bold", C["agent"]),
                t(ax + bw / 2 - 40, top - 14, "Archive (paged out)", 14, "bold", GREY)])
    y = top
    for i, (role, text) in enumerate(history):
        h = 24
        gone = (role, text) in archived
        color = "#94a3b8" if role == "system" else C["agent"] if role == "agent" else C["tool"]
        box = (f'<rect x="{{x}}" y="{y}" width="{bw - 80}" height="{h - 4}" rx="5" fill="{color}" fill-opacity="0.15" '
               f'stroke="{color}"/>')
        label = t("{tx}", y + 14, short(f"{role}: {text}", 52), 11, "normal", INK, "start")
        if gone:
            j = archived.index((role, text))
            a = 0.12 + j * 0.05
            out.append(f'<g>{appear(0.0, DUR, a)}' + box.format(x=cx) + label.replace("{tx}", str(cx + 8)) + '</g>')
            ya = top + j * h
            hl = C["data"] if (role, text) in found else color
            out.append(later(f'<rect x="{ax}" y="{ya}" width="{bw - 80}" height="{h - 4}" rx="5" fill="{hl}" '
                             f'fill-opacity="0.15" stroke="{hl}"/>'
                             + t(ax + 8, ya + 14, short(f"{role}: {text}", 52), 11, "normal", INK, "start"), a))
        else:
            out.append(box.format(x=cx) + label.replace("{tx}", str(cx + 8)))
        y += h
    qy = top + len(history) * 24 + 26
    out.extend([later(t(cx, qy, f"Customer: “{question[1]}”", 13, "bold", INK, "start"), 0.5),
                later(t(cx, qy + 26, "Recall from the archive by matching words finds QX7H2P (green)", 13, "bold", C["data"], "start"), 0.62)])
    return picture(7, "Memory for agents", "context ≤ budget; page the rest out; recall on demand", "\n".join(out), "",
                   "Pin what must stay (system prompt, IDs). Page out the oldest. Recall from the archive when a question needs it.")


# ---------------------------------------------------------------------------
# 8. Long-horizon tasks
# ---------------------------------------------------------------------------

def horizon_picture():
    p = Panel(90, 110, 440, 340, (0, 100), (0, 1))
    out = [p.axes(range(0, 101, 20), [0, 0.25, 0.5, 0.75, 1.0], "steps in the task", "P(every step succeeds)")]
    for i, (ps, color) in enumerate(((0.99, C["data"]), (0.95, C["tool"]), (0.90, C["guard"]))):
        pts = [(n, horizon.chain_success(ps, n)) for n in range(0, 101, 2)]
        out.append(grow_line(p, pts, color, 0.05 + i * 0.1))
        out.append(later(lt(p.px(pts[12][0]) + 6, p.py(pts[12][1]) - 8, f"{ps:.0%} per step", 13, "bold", color, "start"), 0.25 + i * 0.1))
    out.append(seg(p.px(0), p.py(0.5), p.px(100), p.py(0.5), GREY, 1.5, dashed=True))
    side_x, side_y, sw, sh = 590, 96, 330, 400
    rows = []
    for name, res in LONG_TASKS.items():
        rows.append((name, horizon.horizon_minutes(*horizon.fit_logistic(res)), name))
    side = [side_panel(side_x, side_y, sw, sh, "Measure the time horizon", C["obs"]),
            para(side_x + 22, side_y + 56, "Task length (minutes for a skilled person) at which each agent succeeds half the time:", 40, 12, MUTED),
            hbars(side_x + 14, side_y + 116, sw - 20, rows, 120, lambda n: C["agent"] if n.endswith("2026") else "#94a3b8",
                  label_w=110, bar_h=24, gap=14, timing=(0.55, 0.08), fmt="{:.0f} min"),
            para(side_x + 22, side_y + 230, f"Pairwise grading against a professional's work: win rate "
                 f"{horizon.win_rate(PAIRWISE):.0%} (a tie counts half).", 40, 12, INK),
            para(side_x + 22, side_y + sh - 52, "Invented data for teaching; see sources.md for the real studies.", 40, 11, MUTED)]
    return picture(8, "Long-horizon tasks", "P(all n steps) = pⁿ", "\n".join(out), "\n".join(side),
                   "Small per-step error rates compound. Measure agents on whole tasks of known length, and grade the outcome.")


# ---------------------------------------------------------------------------
# The loop in one picture
# ---------------------------------------------------------------------------

LOOP = [
    {"label": "Attempt", "sub": "sample k tries\nlesson 1", "color": IDEA_COLOR[0],
     "caption": "Make several attempts, in parallel or one at a time. Coverage rises fast, then slowly."},
    {"label": "Check", "sub": "tests, judges\nlesson 3", "color": IDEA_COLOR[2],
     "caption": "Run every check you have. Weigh each by how much it knows; check steps, not just the end."},
    {"label": "Pick", "sub": "vote among passing\nlesson 2", "color": IDEA_COLOR[1],
     "caption": "Vote only among attempts that pass. The check's false-pass rate sets the ceiling."},
    {"label": "Repair", "sub": "read the error\nlesson 4", "color": IDEA_COLOR[3],
     "caption": "Nothing passed? Feed the error back and repair, up to a cap. Then hand over to a person."},
    {"label": "Plan", "sub": "search, not greedy\nlesson 5", "color": IDEA_COLOR[4],
     "caption": "For multi-step work, keep several plans open and let the final check choose."},
    {"label": "Remember", "sub": "page and recall\nlesson 7", "color": IDEA_COLOR[6],
     "caption": "Keep the working context inside its budget; page out the rest and recall it on demand."},
    {"label": "Learn", "sub": "keep checked work\nlesson 6", "color": IDEA_COLOR[5],
     "caption": "Keep only work that passed a strict check as examples. Never let the loop grade itself."},
    {"label": "Evaluate", "sub": "whole tasks\nlesson 8", "color": IDEA_COLOR[7],
     "caption": "Measure success on whole tasks of known length, graded against a person's work."},
    {"label": "Budget", "sub": "spend where it helps\nlab 9", "color": C["agent"],
     "caption": "Give extra attempts where they add most, and stop as soon as a strict check passes."},
    {"label": "Ship", "sub": "or hand over", "color": C["data"],
     "caption": "Every step above leaves a number you can log, chart and tune."},
]


def loop_map():
    return story_flow("How an agent improves itself at run time", "Badges are the order of the steps; each box names its lesson",
                      LOOP, per_row=5, seconds_per_stage=2.6)


PICTURES = {
    "01-repeated-sampling.svg": coverage_picture,
    "02-choosing-the-answer.svg": selection_picture,
    "03-weak-verifiers.svg": verifier_picture,
    "04-feedback-loops.svg": feedback_picture,
    "05-planning-search.svg": search_picture,
    "06-self-improvement.svg": improve_picture,
    "07-agent-memory.svg": memory_picture,
    "08-long-horizon.svg": horizon_picture,
    "self-improving-loop.svg": loop_map,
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
