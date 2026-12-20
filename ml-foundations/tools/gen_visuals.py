#!/usr/bin/env python3
"""
Generate the animated SVG pictures for the Machine Learning Foundations module
(ml-foundations/assets/).

No third-party dependencies. Run from the repository root:

    python3 ml-foundations/tools/gen_visuals.py

It reuses the drawing helpers and colour palette from tools/gen_visuals.py and
tools/gen_course_visuals.py (read-only), so these pictures match the rest of the
repository. Every chart is computed from the lab engine in ml-foundations/labs/mlmath
and the lab data, so a picture changes when you change the data and run this again.

Each of the nine ideas has one drawing function that takes a panel (where to draw and how
big). The same function draws the large picture for the lesson and the small tile on the
one-page poster, so the two always agree.
"""

from __future__ import annotations

import math
import os
import sys
import textwrap
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.dirname(MODULE)
OUT_DIR = os.path.join(MODULE, "assets")
LABS = os.path.join(MODULE, "labs")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, LABS)

from gen_visuals import C, story_flow, svg_doc, t  # noqa: E402
from gen_course_visuals import GREY, INK, MUTED, appear, arrow_defs, draw_path  # noqa: E402

import lab02_nearest_neighbours as lab02  # noqa: E402
import lab06_entropy as lab06  # noqa: E402
from mlmath import bayes, knn, logistic, pca, regression as reg, vectors as vec  # noqa: E402
from mlmath.data import ESCALATION, INJECTION, KB, LATENCY, SPAM, TICKET_SIZE, TICKETS  # noqa: E402
from mlmath.embed import embed  # noqa: E402
from mlmath.entropy import entropy, binary_entropy  # noqa: E402

W, H = 960, 560          # one idea per picture: 16:9, readable on a projector
DUR = 10                 # seconds per animation cycle
GRID = "#e2e8f0"
PANEL_BG = "#f8fafc"
INTENT_COLOR = {"billing": C["router"], "access": "#d97706", "hardware": C["data"], "shipping": C["edge"]}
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


# ---------------------------------------------------------------------------
# 1. Cosine similarity
# ---------------------------------------------------------------------------

KB_SHORT = {"KB01": "Refund double charge", "KB02": "Reset password", "KB03": "Unlock account",
            "KB04": "Track delivery", "KB05": "Laptop screen", "KB06": "Report phishing",
            "KB07": "Change subscription", "KB08": "Book travel"}
COS_A, COS_B, COS_C = (4.0, 1.2), (1.6, 3.4), (2.0, 0.6)


def draw_cosine(p):
    out = [p.axes(range(0, 5), range(0, 5), "dimension 1", "dimension 2")]
    a, b, c = COS_A, COS_B, COS_C
    ang_a, ang_b = math.atan2(a[1], a[0]), math.atan2(b[1], b[0])
    r = 1.1
    arc = [(r * math.cos(ang_a + (ang_b - ang_a) * k / 30), r * math.sin(ang_a + (ang_b - ang_a) * k / 30))
           for k in range(31)]
    out.extend([
        f'<path d="{p.path_d([(0, 0)] + arc)} Z" fill="{C["cache"]}" fill-opacity="0.15" opacity="0">'
        f'{appear(0.32, DUR)}</path>',
        later(p.polyline(arc, C["cache"], 2), 0.32),
    ])
    mid = (ang_a + ang_b) / 2
    cosab = vec.cosine(a, b)
    out.extend([
        later(t(p.px(1.5 * math.cos(mid)), p.py(1.5 * math.sin(mid)) + 5, "θ", p.fs(18), "bold", C["cache"]), 0.34),
        vector(p, 0, 0, *a, C["agent"], "va", 0.05),
        vector(p, 0, 0, *b, C["cache"], "vb", 0.18),
        vector(p, 0, 0, *c, "#94a3b8", "vc", 0.55, width=3),
    ])
    if not p.small:
        out.extend([
            later(lt(p.px(a[0]), p.py(a[1]) - 16, "a: the question", 14, "bold", C["agent"], "end"), 0.1),
            later(t(p.px(b[0]) + 8, p.py(b[1]) - 8, "b: a document", 14, "bold", C["cache"], "start"), 0.22),
            later(lt(p.px(c[0]) - 40, p.py(c[1]) + 30, "a shorter question on the same topic: cos = 1.00",
                    13, "normal", MUTED, "start"), 0.58),
        ])
        box_x, box_y = p.px(2.45), p.py(4.55)
        out.append(later(f'<rect x="{box_x}" y="{box_y}" width="{p.px(4.45) - box_x:.0f}" height="58" rx="10" '
                         f'fill="#ffffff" stroke="{C["cache"]}"/>'
                         + t((box_x + p.px(4.45)) / 2, box_y + 24, f"θ = {vec.angle_degrees(a, b):.1f}°", 15, "bold", INK)
                         + t((box_x + p.px(4.45)) / 2, box_y + 46, f"cos θ = {cosab:.2f}", 15, "bold", C["cache"]),
                         0.4))
    return "\n".join(out)


def cosine_side(x, y, w, h):
    q = embed("I want my money back for a double charge")
    scored = sorted(((vec.cosine(q, embed(tt + " " + body)), k) for k, (tt, body) in KB.items()), reverse=True)[:5]
    out = [side_panel(x, y, w, h, "In an agent: RAG retrieval", C["cache"]),
           para(x + 22, y + 56, "Question: “I want my money back for a double charge”. "
                "Rank articles by cosine, keep those above the floor.", 40, 12, MUTED)]
    rows = [(KB_SHORT[k], s, s) for s, k in scored]
    out.extend([
        hbars(x + 14, y + 120, w - 20, rows, 1.0, lambda s: C["cache"] if s >= 0.3 else "#cbd5e1",
              label_w=150, bar_h=22, gap=12, timing=(0.62, 0.05), limit=(0.3, "floor 0.3")),
        para(x + 22, y + h - 62, "The same score drives a semantic cache: reuse an answer when a new "
             "question scores 0.9 or more with a cached one.", 40, 12, INK),
    ])
    return "\n".join(out)


def cosine_picture():
    chart = draw_cosine(Panel(80, 100, 440, 380, (-0.3, 4.7), (-0.3, 4.7)))
    return picture(1, "Cosine similarity", "cos θ = a·b / (‖a‖ ‖b‖)", chart, cosine_side(590, 96, 330, 400),
                   "Direction is meaning, length is not. Cosine is 1 for the same direction, 0 for unrelated, −1 for opposite.",
                   (("va", C["agent"]), ("vb", C["cache"]), ("vc", "#94a3b8")))


# ---------------------------------------------------------------------------
# 2. Nearest neighbours
# ---------------------------------------------------------------------------

def draw_knn(p):
    out = [p.axes(range(0, 8), range(0, 6), "feature 1", "feature 2")]
    pts = [q for grp in lab02.POINTS_2D.values() for q in grp]
    labels = [lab for lab, grp in lab02.POINTS_2D.items() for _ in grp]
    qx, qy = lab02.QUERY_2D
    guess, near = knn.predict(lab02.QUERY_2D, pts, labels, k=3)
    radius = near[-1][1]
    rpx = radius / (p.xr[1] - p.xr[0]) * p.w
    out.append(f'<circle cx="{p.px(qx):.1f}" cy="{p.py(qy):.1f}" r="{rpx:.1f}" fill="{INTENT_COLOR[guess]}" '
               f'fill-opacity="0.07" stroke="{INTENT_COLOR[guess]}" stroke-width="2" stroke-dasharray="6 5" '
               f'opacity="0">{appear(0.55, DUR)}</circle>')
    for rank, (i, d) in enumerate(near):
        a = 0.2 + rank * 0.1
        out.append(seg(*p.pt(qx, qy), *p.pt(*pts[i]), INTENT_COLOR[labels[i]], 3, a=a))
        if not p.small:
            (sx, sy), (ex, ey) = p.pt(qx, qy), p.pt(*pts[i])
            ln = math.dist((sx, sy), (ex, ey)) or 1
            nx, ny = -(ey - sy) / ln * 16, (ex - sx) / ln * 16   # push the label off the line
            mx, my = sx + (ex - sx) * 0.55 + nx, sy + (ey - sy) * 0.55 + ny
            out.append(later(lt(mx, my + 4, f"{d:.2f}", 13, "bold", INTENT_COLOR[labels[i]]), a + 0.02))
    for (x, y), lab in zip(pts, labels):
        cx, cy = p.pt(x, y)
        if lab == "billing":
            out.append(dot(cx, cy, p.fs(9), INTENT_COLOR[lab]))
        else:
            s = p.fs(9)
            out.append(f'<rect x="{cx - s:.1f}" y="{cy - s:.1f}" width="{2 * s}" height="{2 * s}" rx="2" '
                       f'fill="{INTENT_COLOR[lab]}" stroke="#ffffff" stroke-width="1.5"/>')
    qx_, qy_ = p.pt(qx, qy)
    s = p.fs(13)
    out.append(f'<path d="M{qx_},{qy_ - s} L{qx_ + s * 0.3},{qy_ - s * 0.3} L{qx_ + s},{qy_} L{qx_ + s * 0.3},'
               f'{qy_ + s * 0.3} L{qx_},{qy_ + s} L{qx_ - s * 0.3},{qy_ + s * 0.3} L{qx_ - s},{qy_} '
               f'L{qx_ - s * 0.3},{qy_ - s * 0.3} Z" fill="{INK}"/>')
    if not p.small:
        out.append(t(qx_ - 16, qy_ - 16, "new ticket", 13, "bold", INK, "end"))
        votes = Counter(labels[i] for i, _d in near)
        txt = " · ".join(f"{lab} {n}" for lab, n in votes.most_common())
        out.extend([
            later(f'<rect x="{p.px(3.0):.0f}" y="{p.py(5.4):.0f}" width="300" height="34" rx="9" '
                  f'fill="#ffffff" stroke="{INTENT_COLOR[guess]}" stroke-width="2"/>'
                  + t(p.px(3.0) + 150, p.py(5.4) + 22, f"k = 3 votes: {txt} → {guess}", 14, "bold",
                      INTENT_COLOR[guess]), 0.65),
            t(p.px(0.3), p.py(5.1), "● billing", 13, "bold", INTENT_COLOR["billing"], "start"),
            t(p.px(1.6), p.py(5.1), "■ access", 13, "bold", INTENT_COLOR["access"], "start"),
        ])
    return "\n".join(out)


def knn_side(x, y, w, h):
    ticket = "I was charged twice and want a refund for the delivery"
    vecs = [embed(tt) for tt, _ in TICKETS]
    labs = [lab for _, lab in TICKETS]
    guess, near = knn.predict(embed(ticket), vecs, labs, 3, knn.cosine_distance)
    out = [side_panel(x, y, w, h, "In an agent: route by example", C["edge"]),
           para(x + 22, y + 56, f"New ticket: “{ticket}”", 40, 12, MUTED)]
    yy = y + 110
    for rank, (i, d) in enumerate(near):
        a = 0.3 + rank * 0.1
        lab = labs[i]
        out.append(later(f'<rect x="{x + 18}" y="{yy}" width="{w - 36}" height="50" rx="9" fill="#ffffff" '
                         f'stroke="{INTENT_COLOR[lab]}"/>'
                         + t(x + 30, yy + 20, f"{rank + 1}. {short(TICKETS[i][0], 40)}", 12, "normal", INK, "start")
                         + t(x + 30, yy + 40, f"{lab}  ·  cosine distance {d:.2f}", 12, "bold", INTENT_COLOR[lab], "start"),
                         a))
        yy += 60
    out.extend([
        later(t(x + w / 2, yy + 22, f"Route to: {guess}", 17, "bold", INTENT_COLOR[guess]), 0.65),
        para(x + 22, y + h - 44, "No training step: add a labelled example and the router changes.", 40, 12, INK),
    ])
    return "\n".join(out)


def knn_picture():
    chart = draw_knn(Panel(80, 100, 460, 380, (0, 7), (0, 5.5)))
    return picture(2, "Nearest neighbours", "d(x, q) = √ Σ (xⱼ − qⱼ)²", chart, knn_side(590, 96, 330, 400),
                   "Find the k closest labelled examples and let them vote. Text embeddings use cosine distance (1 − cos).")


# ---------------------------------------------------------------------------
# 3. PCA projection
# ---------------------------------------------------------------------------

def draw_pca(p):
    pts = [list(q) for q in TICKET_SIZE]
    (v,), (lam,), mu, total = pca.components(pts, 1)
    out = [p.axes(range(0, 81, 20), range(0, 41, 10), "words in the ticket", "minutes to resolve")]
    span = min((mu[0] - p.xr[0]) / v[0], (p.xr[1] - mu[0]) / v[0], (mu[1] - p.yr[0]) / v[1], (p.yr[1] - mu[1]) / v[1])
    a0, a1 = (mu[0] - span * v[0], mu[1] - span * v[1]), (mu[0] + span * v[0], mu[1] + span * v[1])
    out.append(later(p.polyline([a0, a1], C["router"], 3), 0.15))
    if not p.small:
        out.append(later(lt(p.px(a1[0]) - 6, p.py(a1[1]) + 22, "PC1", 15, "bold", C["router"], "end"), 0.17))
    for k, x in enumerate(pts):
        z = pca.project(x, mu, v)
        proj = (mu[0] + z * v[0], mu[1] + z * v[1])
        (sx, sy), (ex, ey) = p.pt(*x), p.pt(*proj)
        out.append(seg(sx, sy, ex, ey, "#94a3b8", 1.5, dashed=True, a=0.28 + k * 0.015))
        r = p.fs(7)
        out.append(f'<circle cx="{sx:.1f}" cy="{sy:.1f}" r="{r}" fill="{C["agent"]}" stroke="#ffffff" stroke-width="1.5">'
                   f'<animate attributeName="cx" values="{sx:.1f};{sx:.1f};{ex:.1f};{ex:.1f};{sx:.1f}" '
                   f'keyTimes="0;0.5;0.62;0.92;1" dur="{DUR}s" repeatCount="indefinite"/>'
                   f'<animate attributeName="cy" values="{sy:.1f};{sy:.1f};{ey:.1f};{ey:.1f};{sy:.1f}" '
                   f'keyTimes="0;0.5;0.62;0.92;1" dur="{DUR}s" repeatCount="indefinite"/></circle>')
    mx, my = p.pt(*mu)
    out.append(dot(mx, my, p.fs(8), INK))
    if not p.small:
        out.extend([
            lt(mx + 14, my + 24, "μ (the mean)", 13, "bold", INK, "start"),
            later(f'<rect x="{p.px(2):.0f}" y="{p.py(39):.0f}" width="250" height="56" rx="10" fill="#ffffff" '
                  f'stroke="{C["router"]}"/>'
                  + t(p.px(2) + 125, p.py(39) + 23, "2 numbers → 1 number (z)", 14, "bold", INK)
                  + t(p.px(2) + 125, p.py(39) + 45, f"variance retained {lam / total:.1%}", 14, "bold", C["router"]),
                  0.64),
        ])
    return "\n".join(out)


def pca_side(x, y, w, h):
    _comps, values, _mu, total = pca.components([embed(tt) for tt, _ in TICKETS], 4)
    out = [side_panel(x, y, w, h, "In an agent: see the embedding space", C["router"]),
           para(x + 22, y + 56, "24 ticket embeddings have 9 dimensions. How much does each component keep?", 40, 12, MUTED)]
    cum, rows = 0.0, []
    for i, val in enumerate(values, 1):
        cum += val
        rows.append((f"PC1 to PC{i}", cum / total, cum / total))
    out.extend([
        hbars(x + 14, y + 120, w - 20, rows, 1.0, lambda s: C["router"] if s >= 0.9 else "#a78bfa",
              label_w=96, bar_h=24, gap=14, timing=(0.62, 0.06), fmt="{:.0%}", limit=(0.9, "90%")),
        para(x + 22, y + h - 92, "Plot tickets on PC1 and PC2 to spot clusters, a new topic with no article, "
             "or this week's questions drifting from last month's.", 40, 12, INK),
    ])
    return "\n".join(out)


def pca_picture():
    chart = draw_pca(Panel(80, 100, 460, 380, (0, 82), (0, 42)))
    return picture(3, "PCA projection", "z = v · (x − μ),  ‖v‖ = 1", chart, pca_side(590, 96, 330, 400),
                   "Find the direction the data spreads most (PC1), then describe each point by where it lands on it.")


# ---------------------------------------------------------------------------
# 4. Bayes' rule
# ---------------------------------------------------------------------------

def bayes_counts():
    c = bayes.expected_counts(INJECTION["prior"], INJECTION["recall"], INJECTION["false_positive_rate"],
                              INJECTION["volume"])
    return c, bayes.posterior(INJECTION["prior"], INJECTION["recall"], INJECTION["false_positive_rate"])


def bayes_tree(x, y, w, h, fs, small):
    """The natural-frequency tree: 10,000 results split into attacks and clean, then flagged or not."""
    c, _post = bayes_counts()
    bw, sw, bh = w * 0.3, w * 0.22, h * 0.15
    lv = [y, y + h * 0.27, y + h * 0.54]
    # key: (x, y, width, label, sub-label, colour, appear-at)
    nodes = {
        "root": (x + w / 2 - bw / 2, lv[0], bw, f"{INJECTION['volume']:,} tool results", "", INK, 0.02),
        "bad": (x + w * 0.25 - bw / 2, lv[1], bw, f"{c['bad']:.0f} attacks", f"prior {INJECTION['prior']:.1%}",
                C["guard"], 0.12),
        "good": (x + w * 0.75 - bw / 2, lv[1], bw, f"{c['good']:,.0f} clean", "", GREY, 0.12),
        "tp": (x + w * 0.02, lv[2], sw, f"{c['caught']:.1f} flagged", "95% caught", C["guard"], 0.24),
        "fn": (x + w * 0.27, lv[2], sw, f"{c['missed']:.1f} missed", "", GREY, 0.24),
        "fp": (x + w * 0.52, lv[2], sw, f"{c['false_alarms']:.0f} flagged", "2% false alarm", "#d97706", 0.3),
        "tn": (x + w * 0.76, lv[2], sw, f"{c['quiet_good']:,.0f} pass", "", GREY, 0.3),
    }
    out = []
    for parent, kids in (("root", ("bad", "good")), ("bad", ("tp", "fn")), ("good", ("fp", "tn"))):
        px_, py_, pw = nodes[parent][:3]
        for k in kids:
            kx, ky, kw = nodes[k][:3]
            out.append(seg(px_ + pw / 2, py_ + bh, kx + kw / 2, ky, "#94a3b8", 2, a=nodes[k][6]))
    for nx, ny, nw, label, sub, color, a in nodes.values():
        show_sub = bool(sub) and not small
        out.append(later(f'<rect x="{nx:.1f}" y="{ny:.1f}" width="{nw:.1f}" height="{bh:.1f}" rx="10" fill="{color}" '
                         f'fill-opacity="0.10" stroke="{color}" stroke-width="2"/>'
                         + t(nx + nw / 2, ny + bh / 2 + (0 if show_sub else fs(5)), label, fs(14), "bold", color)
                         + (t(nx + nw / 2, ny + bh / 2 + 18, sub, 11, "normal", MUTED) if show_sub else ""), a))
    return out


def bayes_bar(x, y, w, h, fs):
    """Everything the guardrail flagged, split into real and false alarms."""
    c, post = bayes_counts()
    by = y + h * 0.82
    total = c["caught"] + c["false_alarms"]
    tw = w * 0.96
    real_w = c["caught"] / total * tw
    return [
        later(t(x + w * 0.02, by - 10, f"All {total:.0f} flagged results:", fs(14), "bold", INK, "start"), 0.45),
        later(f'<rect x="{x + w * 0.02:.1f}" y="{by:.1f}" width="{real_w:.1f}" height="{h * 0.11:.1f}" '
              f'fill="{C["guard"]}" fill-opacity="0.85"/>'
              f'<rect x="{x + w * 0.02 + real_w:.1f}" y="{by:.1f}" width="{tw - real_w:.1f}" height="{h * 0.11:.1f}" '
              f'fill="#f59e0b" fill-opacity="0.55"/>'
              + t(x + w * 0.02 + real_w / 2, by + h * 0.075, f"{post:.0%} real", fs(13), "bold", "#ffffff")
              + t(x + w * 0.02 + real_w + (tw - real_w) / 2, by + h * 0.075,
                  f"{1 - post:.0%} false alarms", fs(13), "bold", INK), 0.5),
    ]


def draw_bayes(x, y, w, h, small=False):
    fs = (lambda s: max(9, round(s * 0.72))) if small else (lambda s: s)
    return "\n".join(bayes_tree(x, y, w, h, fs, small) + bayes_bar(x, y, w, h, fs))


def bayes_side(x, y, w, h):
    post = bayes.posterior(INJECTION["prior"], INJECTION["recall"], INJECTION["false_positive_rate"])
    prior = SPAM["spam"] / SPAM["emails"]
    spam_post = bayes.posterior(prior, SPAM["spam_with_word"] / SPAM["spam"],
                                SPAM["other_with_word"] / (SPAM["emails"] - SPAM["spam"]))
    out = [side_panel(x, y, w, h, "In an agent: trust a guardrail alarm?", C["guard"]),
           t(x + w / 2, y + 74, "P(attack | flag) =", 15, "normal", INK),
           t(x + w / 2, y + 100, "P(flag | attack) · P(attack) / P(flag)", 14, "normal", MUTED),
           later(t(x + w / 2, y + 150, f"{post:.0%}", 44, "bold", C["guard"]), 0.55),
           later(para(x + 22, y + 182, "A detector that catches 95% of attacks is right only about 1 time in 5 when it "
                      "fires, because attacks are rare. Quarantine flagged results for review; block only on "
                      "high confidence.", 40, 12, INK), 0.6),
           f'<line x1="{x + 22}" y1="{y + 278}" x2="{x + w - 22}" y2="{y + 278}" stroke="{GRID}"/>',
           t(x + 22, y + 304, f"The spam filter version (word “{SPAM['word']}”):", 13, "bold", INK, "start"),
           para(x + 22, y + 328, f"{SPAM['spam']} of {SPAM['emails']} emails are spam ({prior:.0%}). The word lifts it "
                f"to {spam_post:.0%}, not to P(word | spam) = {SPAM['spam_with_word'] / SPAM['spam']:.0%}.", 40, 12, MUTED)]
    return "\n".join(out)


def bayes_picture():
    chart = draw_bayes(60, 104, 500, 380)
    return picture(4, "Bayes' rule", "P(A | B) = P(B | A) · P(A) / P(B)", chart, bayes_side(590, 96, 330, 400),
                   "Count it as people: out of 10,000, how many alarms are real? Rare events make most alarms false.")


# ---------------------------------------------------------------------------
# 5. Logistic regression
# ---------------------------------------------------------------------------

def logistic_fit():
    xs, ys = [x for x, _ in ESCALATION], [y for _, y in ESCALATION]
    w, b = logistic.train(xs, ys)
    return xs, ys, w, b


def draw_logistic(p):
    xs, ys, w, b = logistic_fit()
    boundary = -b / w
    out = [f'<rect x="{p.px(boundary):.1f}" y="{p.y}" width="{p.px(p.xr[1]) - p.px(boundary):.1f}" height="{p.h}" '
           f'fill="{C["human"]}" fill-opacity="0.06"/>',
           p.axes(range(0, 9), (0, 0.25, 0.5, 0.75, 1), "earlier contacts by the customer", "p(needs a person)")]
    out.append(f'<rect x="{p.x}" y="{p.y}" width="{p.px(boundary) - p.x:.1f}" height="{p.h}" fill="{C["agent"]}" '
               f'fill-opacity="0.05"/>')
    curve = [(x / 10, logistic.sigmoid(w * x / 10 + b)) for x in range(-5, 86)]
    pts_px = [p.pt(*q) for q in curve]
    out.extend([
        draw_path(p.path_d(curve), path_length(pts_px), C["agent"], 0.1, DUR, grow=0.3, width=4),
        seg(p.x, p.py(0.5), p.x + p.w, p.py(0.5), C["human"], 2, dashed=True),
        seg(p.px(boundary), p.y, p.px(boundary), p.y + p.h, C["human"], 2, dashed=True, a=0.45),
    ])
    seen = Counter()
    for x, y in zip(xs, ys):
        k = seen[(x, y)]
        seen[(x, y)] += 1
        off = (k * 0.035) * (-1 if y else 1)
        color = C["human"] if y else C["agent"]
        out.append(dot(p.px(x), p.py(y + off), p.fs(7), color))
    # a dot that rides the curve
    vals = ";".join(f"{px:.1f},{py:.1f}" for px, py in pts_px[::3])
    n = len(pts_px[::3])
    kt = ";".join(f"{0.1 + 0.8 * i / (n - 1):.3f}" for i in range(n))
    out.append(f'<circle r="{p.fs(8)}" fill="{INK}" stroke="#ffffff" stroke-width="2">'
               f'<animateMotion dur="{DUR}s" repeatCount="indefinite" values="{pts_px[0][0]:.1f},{pts_px[0][1]:.1f};{vals};'
               f'{pts_px[-1][0]:.1f},{pts_px[-1][1]:.1f}" keyTimes="0;{kt};1"/></circle>')
    if not p.small:
        out.extend([
            t(p.px(0.2), p.py(0.5) - 8, "threshold 0.5", 12, "bold", C["human"], "start"),
            later(t(p.px(boundary) - 8, p.y + 22, "agent keeps it", 14, "bold", C["agent"], "end"), 0.5),
            later(t(p.px(boundary) + 8, p.y + 22, "send to a person", 14, "bold", C["human"], "start"), 0.5),
            later(lt(p.px(boundary) + 8, p.py(0.42), f"z = 0 at x = {boundary:.1f}", 12, "bold", C["human"],
                     "start"), 0.5),
            t(p.px(8.4), p.py(0.18), minus(f"z = {w:.2f}x {b:+.2f}").replace("x \u2212", "x \u2212 "),
              14, "bold", C["agent"], "end"),
            t(p.px(8.4), p.py(0.08), "p = 1 / (1 + e⁻ᶻ)", 14, "bold", C["agent"], "end"),
        ])
    return "\n".join(out)


def logistic_side(x, y, w, h):
    xs, ys, wt, b = logistic_fit()
    ps = [logistic.sigmoid(wt * v + b) for v in xs]
    out = [side_panel(x, y, w, h, "In an agent: when to hand over", C["agent"]),
           para(x + 22, y + 56, "The threshold is a business choice. Lower it and fewer upset customers slip "
                "past, but people handle more tickets.", 40, 12, MUTED)]
    cols = [x + 30, x + 110, x + 190, x + 262]
    for cx, head in zip(cols, ("threshold", "to a person", "precision", "recall")):
        out.append(t(cx, y + 136, head, 12, "bold", MUTED, "start"))
    for i, thr in enumerate((0.3, 0.5, 0.7, 0.9)):
        cf = logistic.confusion(ys, ps, thr)
        yy = y + 166 + i * 34
        vals = (f"{thr:.1f}", f"{cf['tp'] + cf['fp']} of 24", f"{cf['precision']:.0%}", f"{cf['recall']:.0%}")
        out.append(later(f'<rect x="{x + 18}" y="{yy - 20}" width="{w - 36}" height="28" rx="6" '
                         f'fill="{C["agent"] if i == 1 else "#ffffff"}" fill-opacity="0.08" stroke="{GRID}"/>'
                         + "".join(t(cx, yy, v, 13, "bold" if j == 0 else "normal", INK, "start")
                                   for j, (cx, v) in enumerate(zip(cols, vals))), 0.55 + i * 0.05))
    out.append(para(x + 22, y + h - 62, "Log p for every decision, so you can move the threshold later and see "
                    "what would have changed.", 40, 12, INK))
    return "\n".join(out)


def logistic_picture():
    chart = draw_logistic(Panel(90, 100, 450, 370, (-0.5, 8.5), (-0.12, 1.12)))
    return picture(5, "Logistic regression", "p = 1 / (1 + e⁻ᶻ),  z = wx + b", chart, logistic_side(590, 96, 330, 400),
                   "A straight line z = wx + b, squashed into a probability between 0 and 1. Trained on 24 past tickets.")


# ---------------------------------------------------------------------------
# 6. Binary entropy
# ---------------------------------------------------------------------------

def draw_entropy(p):
    out = [p.axes((0, 0.25, 0.5, 0.75, 1), (0, 0.25, 0.5, 0.75, 1), "p = P(yes)", "H(p) in bits")]
    curve = [(k / 200, binary_entropy(k / 200)) for k in range(201)]
    pts_px = [p.pt(*q) for q in curve]
    out.extend([
        f'<path d="{p.path_d(curve)} L{p.px(1):.1f},{p.py(0):.1f} L{p.px(0):.1f},{p.py(0):.1f} Z" '
        f'fill="{C["human"]}" fill-opacity="0.07"/>',
        draw_path(p.path_d(curve), path_length(pts_px), C["human"], 0.05, DUR, grow=0.3, width=4),
    ])
    for pv, a, label in ((0.5, 0.4, "a fair coin: 1 bit"), (0.802, 0.55, "80% yes: still 0.72 bits")):
        hx, hy = p.pt(pv, binary_entropy(pv))
        out.extend([
            seg(hx, hy, hx, p.py(0), "#94a3b8", 1.5, dashed=True, a=a),
            dot(hx, hy, p.fs(8), C["human"], a=a),
        ])
        if not p.small:
            out.append(later(lt(hx - (14 if pv > 0.6 else 0), hy - 14, label, 13, "bold", INK,
                                "end" if pv > 0.6 else "middle"), a))
    if not p.small:
        out.extend([
            t(p.px(0.02), p.py(0.06), "sure: 0 bits", 12, "bold", MUTED, "start"),
            t(p.px(0.98), p.py(0.06), "sure: 0 bits", 12, "bold", MUTED, "end"),
        ])
    return "\n".join(out)


# Short bar labels for lab 6's five router outputs, in the same order.
ROUTER_SHORT = ["Refund double charge", "Reset link fails", "Charged, parcel lost", "Locked out + charged",
                "Thanks for the help"]


def entropy_side(x, y, w, h):
    out = [side_panel(x, y, w, h, "In an agent: is the router sure?", C["human"]),
           para(x + 22, y + 56, "Entropy of a 4-way router's probabilities. Above 1 bit, ask a person.", 40, 12, MUTED)]
    rows = []
    for label, probs in zip(ROUTER_SHORT, lab06.ROUTER_OUTPUTS.values()):
        rows.append((label, entropy(probs), entropy(probs) > 1.0))
    out.extend([
        hbars(x + 14, y + 112, w - 20, rows, 2.0, lambda unsure: C["human"] if unsure else C["data"],
              label_w=158, bar_h=24, gap=14, timing=(0.62, 0.05), fmt="{:.2f}", size=11, limit=(1.0, "1 bit")),
        para(x + 22, y + h - 76, "Cross-entropy, −log₂ p(true answer), is the loss every LLM is trained on: "
             "confident and wrong costs the most.", 40, 12, INK),
    ])
    return "\n".join(out)


def entropy_picture():
    chart = draw_entropy(Panel(90, 100, 450, 370, (0, 1), (0, 1.12)))
    return picture(6, "Binary entropy", "H = −Σ p log₂ p", chart, entropy_side(590, 96, 330, 400),
                   "Entropy is uncertainty in bits: 0 when the outcome is sure, 1 bit for a fair coin, log₂(n) for n equal choices.")


# ---------------------------------------------------------------------------
# 7. Linear regression
# ---------------------------------------------------------------------------

def draw_linreg(p):
    xs, ys = [x for x, _ in LATENCY], [y for _, y in LATENCY]
    w, b = reg.fit_least_squares(xs, ys)
    out = [p.axes(range(0, 801, 200), range(0, 11, 2), "output tokens in the answer", "seconds to stream it")]
    line_pts = [(0, b), (850, reg.predict(850, w, b))]
    out.append(draw_path(p.path_d(line_pts), path_length([p.pt(*q) for q in line_pts]), C["data"], 0.08, DUR,
                         grow=0.2, width=4))
    for k, (x, y) in enumerate(zip(xs, ys)):
        out.append(seg(*p.pt(x, y), *p.pt(x, reg.predict(x, w, b)), C["guard"], 2, a=0.35 + k * 0.02))
    for x, y in zip(xs, ys):
        out.append(dot(*p.pt(x, y), p.fs(7), C["agent"]))
    if not p.small:
        out.extend([
            later(t(p.px(30), p.py(9.2), f"ŷ = {w * 1000:.1f} ms × tokens + {b:.2f} s", 15, "bold", C["data"],
                    "start"), 0.2),
            later(lt(p.px(30), p.py(8.4), "slope = time per token (TPOT) · intercept ≈ first token (TTFT)",
                    12, "normal", MUTED, "start"), 0.25),
            later(t(p.px(830), p.py(1.2), f"red = errors; MSE J = {reg.mse(xs, ys, w, b):.3f} s²", 13, "bold",
                    C["guard"], "end"), 0.6),
        ])
    return "\n".join(out)


def linreg_side(x, y, w, h):
    xs, ys = [v for v, _ in LATENCY], [v for _, v in LATENCY]
    wt, b = reg.fit_least_squares(xs, ys)
    rows = [("too flat", reg.mse(xs, ys, 0.008, 1.0), 0), ("too steep", reg.mse(xs, ys, 0.016, 0.0), 0),
            ("eyeballed", reg.mse(xs, ys, 0.012, 0.4), 1), ("least squares", reg.mse(xs, ys, wt, b), 1)]
    out = [side_panel(x, y, w, h, "In an agent: budget time and tokens", C["data"]),
           para(x + 22, y + 56, "Score each candidate line by its mean squared error (lower is better):", 40, 12, MUTED)]
    out.append(hbars(x + 14, y + 104, w - 20, rows, 2.6, lambda good: C["data"] if good else "#f59e0b", label_w=110,
                     bar_h=24, gap=12, timing=(0.62, 0.05), fmt="{:.3f}"))
    cap = (12 - b) / wt
    out.append(para(x + 22, y + h - 108, f"Use it: a 12 s tool timeout fits about {cap:.0f} output tokens, so set "
                    "max_tokens below that with a margin. Predict cost per call the same way.", 40, 12, INK))
    return "\n".join(out)


def linreg_picture():
    chart = draw_linreg(Panel(90, 100, 450, 370, (0, 850), (0, 10.5)))
    return picture(7, "Linear regression", "ŷ = wx + b,  J = (1/n) Σ (ŷ − y)²", chart, linreg_side(590, 96, 330, 400),
                   "Fit the straight line that makes the squared errors (red) as small as possible on average.")


# ---------------------------------------------------------------------------
# 8. Partial derivative
# ---------------------------------------------------------------------------

XS_K = [x / 1000 for x, _ in LATENCY]
YS_K = [y for _, y in LATENCY]
B_FIXED = 2.0


def draw_partial(p):
    out = [p.axes(range(0, 19, 3), range(0, 21, 5), "w (seconds per 1,000 tokens), with b fixed at 2", "loss J(w, b)")]
    curve = [(k / 10, reg.mse(XS_K, YS_K, k / 10, B_FIXED)) for k in range(0, 181)]
    out.append(p.polyline(curve, "#b45309", 4))
    w_best = sum(x * (y - B_FIXED) for x, y in zip(XS_K, YS_K)) / sum(x * x for x in XS_K)
    for i, w0 in enumerate((3.0, w_best, 15.0)):
        a = 0.15 + i * 0.22
        j0 = reg.mse(XS_K, YS_K, w0, B_FIXED)
        g, _gb = reg.gradients(XS_K, YS_K, w0, B_FIXED)
        half = 2.2
        tan = [(w0 - half, j0 - g * half), (w0 + half, j0 + g * half)]
        out.extend([
            later(p.polyline(tan, C["guard"], 3), a),
            dot(*p.pt(w0, j0), p.fs(8), C["guard"], a=a),
        ])
        if not p.small:
            if g < -0.05:
                lx, ly, anchor, hint = p.px(w0) + 18, p.py(j0) - 4, "start", "→ downhill: increase w"
            elif g > 0.05:
                lx, ly, anchor, hint = p.px(w0) - 18, p.py(j0) - 4, "end", "← downhill: decrease w"
            else:
                lx, ly, anchor, hint = p.px(w0), p.py(j0) - 52, "middle", "flat: the bottom of this slice"
            out.extend([
                later(lt(lx, ly, minus(f"∂J/∂w = {g:+.2f}" if abs(g) >= 0.005 else "∂J/∂w = 0.00"), 15, "bold", C["guard"], anchor), a + 0.02),
                later(lt(lx, ly + 20, hint, 12, "normal", INK, anchor), a + 0.04),
            ])
    return "\n".join(out)


def partial_side(x, y, w, h):
    gw, gb = reg.gradients(XS_K, YS_K, 6.0, B_FIXED)
    nw = reg.numeric_derivative(lambda v: reg.mse(XS_K, YS_K, v, B_FIXED), 6.0)
    nb = reg.numeric_derivative(lambda v: reg.mse(XS_K, YS_K, 6.0, v), B_FIXED)
    out = [side_panel(x, y, w, h, "One slope per parameter", "#b45309"),
           para(x + 22, y + 56, "Hold every other parameter still and ask: if I nudge this one, how fast does the "
                "loss change?", 40, 12, MUTED),
           t(x + 22, y + 124, "∂J/∂w = (2/n) Σ xᵢ (ŷᵢ − yᵢ)", 14, "bold", INK, "start"),
           t(x + 22, y + 150, "∂J/∂b = (2/n) Σ (ŷᵢ − yᵢ)", 14, "bold", INK, "start"),
           t(x + 22, y + 192, "At w = 6, b = 2:", 13, "bold", MUTED, "start")]
    for i, (name, f, n) in enumerate((("∂J/∂w", gw, nw), ("∂J/∂b", gb, nb))):
        yy = y + 222 + i * 40
        out.append(later(f'<rect x="{x + 18}" y="{yy - 22}" width="{w - 36}" height="32" rx="7" fill="#ffffff" '
                         f'stroke="{GRID}"/>' + t(x + 30, yy, minus(f"{name}: formula {f:+.3f}, nudge test {n:+.3f}"), 13,
                                                   "normal", INK, "start"), 0.62 + i * 0.06))
    out.append(para(x + 22, y + h - 76, "The gradient (∂J/∂w, ∂J/∂b) points uphill. PyTorch and JAX compute it for "
                    "billions of weights (autograd).", 40, 12, INK))
    return "\n".join(out)


def partial_picture():
    chart = draw_partial(Panel(90, 100, 450, 370, (0, 18), (0, 20)))
    return picture(8, "Partial derivative", "∂J/∂w = (2/n) Σ xᵢ (ŷᵢ − yᵢ)", chart, partial_side(590, 96, 330, 400),
                   "A slice of the loss with b held still. The tangent's slope is the partial derivative: its sign says which way is downhill.")


# ---------------------------------------------------------------------------
# 9. Gradient descent
# ---------------------------------------------------------------------------

def contour_ellipse(level, n=90):
    """Points (w, b) where J(w, b) = J* + level, from the quadratic's Hessian."""
    w0, b0 = reg.fit_least_squares(XS_K, YS_K)
    mx2 = sum(x * x for x in XS_K) / len(XS_K)
    mx = sum(XS_K) / len(XS_K)
    a11, a12, a22 = mx2, mx, 1.0          # J - J* = d^T A d with A = [[mean x^2, mean x], [mean x, 1]]
    tr, det = a11 + a22, a11 * a22 - a12 * a12
    l1 = tr / 2 + math.sqrt(tr * tr / 4 - det)
    l2 = tr / 2 - math.sqrt(tr * tr / 4 - det)
    v1 = vec.unit([a12, l1 - a11])
    v2 = [-v1[1], v1[0]]
    r1, r2 = math.sqrt(level / l1), math.sqrt(level / l2)
    return [(w0 + r1 * math.cos(s) * v1[0] + r2 * math.sin(s) * v2[0],
             b0 + r1 * math.cos(s) * v1[1] + r2 * math.sin(s) * v2[1])
            for s in (2 * math.pi * k / n for k in range(n + 1))]


STEPS = 120


def draw_descent(p):
    cid = f"clip{p.x}x{p.y}"
    out = [p.axes(range(0, 15, 2), range(0, 7), "w (seconds per 1,000 tokens)", "b (seconds)"),
           f'<clipPath id="{cid}"><rect x="{p.x}" y="{p.y}" width="{p.w}" height="{p.h}"/></clipPath>',
           f'<g clip-path="url(#{cid})">']
    for k, level in enumerate((28, 14, 7, 3.5, 1.5, 0.6, 0.15)):
        out.append(f'<path d="{p.path_d(contour_ellipse(level))} Z" fill="{C["obs"]}" '
                   f'fill-opacity="0.07" stroke="#94a3b8" stroke-width="1"/>')
    out.append("</g>")
    w0, b0 = reg.fit_least_squares(XS_K, YS_K)
    path = [(w, b) for w, b, _j in reg.gradient_descent(XS_K, YS_K, 0.5, STEPS)]
    pts_px = [p.pt(*q) for q in path]
    out.append(draw_path(p.path_d(path), path_length(pts_px), C["obs"], 0.05, DUR, grow=0.7, width=2.5))
    for k, (px, py) in enumerate(pts_px[:12]):
        out.append(dot(px, py, p.fs(5 if k else 7), C["agent"] if k else INK, a=0.05 + 0.7 * k / STEPS))
    vals = ";".join(f"{x:.1f},{y:.1f}" for x, y in pts_px)
    kt = ";".join(f"{0.05 + 0.7 * i / (len(pts_px) - 1):.4f}" for i in range(len(pts_px)))
    out.append(f'<circle r="{p.fs(9)}" fill="{C["guard"]}" stroke="#ffffff" stroke-width="2">'
               f'<animateMotion dur="{DUR}s" repeatCount="indefinite" values="{pts_px[0][0]:.1f},{pts_px[0][1]:.1f};'
               f'{vals};{pts_px[-1][0]:.1f},{pts_px[-1][1]:.1f}" keyTimes="0;{kt};1"/></circle>')
    mx, my = p.pt(w0, b0)
    out.append(f'<path d="M{mx - 8},{my - 8} L{mx + 8},{my + 8} M{mx - 8},{my + 8} L{mx + 8},{my - 8}" '
               f'stroke="{INK}" stroke-width="3"/>')
    if not p.small:
        out.extend([
            lt(p.px(0) + 12, p.py(0) - 12, "start: w = 0, b = 0", 13, "bold", INK, "start"),
            lt(mx - 12, my + 30, f"minimum ({w0:.1f}, {b0:.2f})", 13, "bold", INK, "end"),
            lt(p.px(13.8), p.py(6.6), f"η = 0.5, {STEPS} steps", 13, "bold", C["obs"], "end"),
        ])
    return "\n".join(out)


def descent_side(x, y, w, h):
    out = [side_panel(x, y, w, h, "The learning rate η decides", C["obs"]),
           para(x + 22, y + 56, "Loss after each step, for four learning rates (log scale):", 40, 12, MUTED)]
    p = Panel(x + 56, y + 96, w - 80, 190, (0, 60), (-2, 2), small=False)
    out.append(f'<rect x="{p.x}" y="{p.y}" width="{p.w}" height="{p.h}" fill="#ffffff" stroke="{GRID}"/>')
    for v in (-2, -1, 0, 1, 2):
        out.extend([
            t(p.x - 6, p.py(v) + 4, f"{10 ** v:g}", 10, "normal", GREY, "end"),
            f'<line x1="{p.x}" y1="{p.py(v):.1f}" x2="{p.x + p.w}" y2="{p.py(v):.1f}" stroke="{GRID}"/>',
        ])
    styles = ((0.01, "#cbd5e1", "0.01 crawls"), (0.1, "#94a3b8", "0.1 slow"), (0.5, C["data"], "0.5 good"),
              (0.9, C["guard"], "0.9 diverges"))
    for i, (lr, color, label) in enumerate(styles):
        losses = [j for _w, _b, j in reg.gradient_descent(XS_K, YS_K, lr, 60)]
        pts = [(k, max(-2.0, min(2.0, math.log10(max(j, 1e-9))))) for k, j in enumerate(losses)]
        pts = pts[: next((k + 1 for k, (_s, v) in enumerate(pts) if v >= 2.0), len(pts))]
        ppx = [p.pt(*q) for q in pts]
        out.extend([
            draw_path(p.path_d(pts), path_length(ppx), color, 0.1 + i * 0.12, DUR, grow=0.3, width=3),
            later(t(x + 22 + (i % 2) * 150, y + 320 + (i // 2) * 22, f"— η = {label}", 12, "bold", color,
                    "start"), 0.1 + i * 0.12),
        ])
    out.append(para(x + 22, y + h - 30, "Same loop trains LLMs: loss, gradient, step.", 44, 12, INK))
    return "\n".join(out)


def descent_picture():
    chart = draw_descent(Panel(90, 100, 450, 370, (-0.5, 14), (-0.5, 7)))
    return picture(9, "Gradient descent", "θ ← θ − η · ∂J/∂θ,  θ = (w, b)", chart, descent_side(590, 96, 330, 400),
                   "Start anywhere, step against the gradient, repeat. The ellipses are lines of equal loss around the minimum (×).")


# ---------------------------------------------------------------------------
# The one-page poster and the agent map
# ---------------------------------------------------------------------------

POSTER = [
    ("Cosine similarity", "cos θ = a·b / (‖a‖ ‖b‖)", "Rank documents for RAG; semantic cache hits"),
    ("Nearest neighbours", "d = √ Σ (xⱼ − qⱼ)²", "Route a ticket by its closest labelled examples"),
    ("PCA projection", "z = v · (x − μ)", "See clusters and drift in embedding space"),
    ("Bayes' rule", "P(A|B) = P(B|A)P(A)/P(B)", "How often a guardrail alarm is real"),
    ("Logistic regression", "p = 1/(1 + e⁻ᶻ)", "Probability a ticket needs a person"),
    ("Binary entropy", "H = −Σ p log₂ p", "Is the router sure? Ask a person if not"),
    ("Linear regression", "ŷ = wx + b, MSE", "Predict latency and cost per call"),
    ("Partial derivative", "∂J/∂w", "Which way is downhill, per parameter"),
    ("Gradient descent", "θ ← θ − η · ∂J/∂θ", "How every model, LLMs too, is trained"),
]


def poster():
    cw, ch, gap, top, left = 400, 330, 20, 96, 30
    w = left * 2 + cw * 3 + gap * 2
    h = top + ch * 3 + gap * 2 + 50
    body = [arrow_defs(), "<defs>" + arrow_marker(C["agent"], "va") + arrow_marker(C["cache"], "vb")
            + arrow_marker("#94a3b8", "vc") + "</defs>",
            t(w / 2, 46, "The maths behind machine learning, and where agents use it", 26, "bold"),
            t(w / 2, 76, "Nine ideas, one formula each. Every chart is computed by the lab code in ml-foundations/labs.",
              15, "normal", MUTED)]
    for i, (name, formula, use) in enumerate(POSTER):
        r, c = divmod(i, 3)
        x, y = left + c * (cw + gap), top + r * (ch + gap)
        color = IDEA_COLOR[i]
        body.extend([
            f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="14" fill="#ffffff" stroke="{GRID}" '
            f'stroke-width="1.5"/>',
            f'<circle cx="{x + 26}" cy="{y + 28}" r="14" fill="{color}"/>',
            t(x + 26, y + 33, str(i + 1), 14, "bold", "#ffffff"),
            t(x + 48, y + 34, name, 18, "bold", INK, "start"),
            t(x + cw / 2, y + 62, formula, 15, "normal", MUTED),
        ])
        panel = Panel(x + 24, y + 78, cw - 48, ch - 136, (0, 1), (0, 1), small=True)
        body.extend([
            TILE[i](panel),
            f'<rect x="{x + 12}" y="{y + ch - 46}" width="{cw - 24}" height="34" rx="8" fill="{color}" '
            f'fill-opacity="0.10"/>',
            t(x + cw / 2, y + ch - 24, use, 13, "bold", color),
        ])
    body.append(t(w / 2, h - 18, "Lessons: ml-foundations/lessons · Labs: ml-foundations/labs · "
                  "Regenerate: python3 ml-foundations/tools/gen_visuals.py", 13, "normal", GREY))
    return svg_doc(w, h, "\n".join(body), "The maths behind machine learning: nine ideas and where agents use them")


def _tile(p, xr, yr):
    return Panel(p.x, p.y, p.w, p.h, xr, yr, small=True)


TILE = [
    lambda p: draw_cosine(_tile(p, (-0.3, 4.7), (-0.3, 4.0))),
    lambda p: draw_knn(_tile(p, (0, 7), (0, 5.5))),
    lambda p: draw_pca(_tile(p, (0, 82), (0, 42))),
    lambda p: draw_bayes(p.x, p.y, p.w, p.h, small=True),
    lambda p: draw_logistic(_tile(p, (-0.5, 8.5), (-0.12, 1.12))),
    lambda p: draw_entropy(_tile(p, (0, 1), (0, 1.12))),
    lambda p: draw_linreg(_tile(p, (0, 850), (0, 10.5))),
    lambda p: draw_partial(_tile(p, (0, 18), (0, 20))),
    lambda p: draw_descent(_tile(p, (-0.5, 14), (-0.5, 7))),
]

AGENT_MAP = [
    {"label": "Embed", "sub": "question → vector\nlesson 1", "color": IDEA_COLOR[0],
     "caption": "The question becomes a vector. Cosine similarity (1) compares it with every document and cached answer."},
    {"label": "Retrieve", "sub": "top k by cosine\nlesson 1", "color": IDEA_COLOR[0],
     "caption": "RAG keeps the top k articles above a floor. A cache hit at cos ≥ 0.9 skips the model call."},
    {"label": "Route", "sub": "k-NN vote\nlesson 2", "color": IDEA_COLOR[1],
     "caption": "Nearest neighbours (2) send the ticket to the team its closest labelled examples belong to."},
    {"label": "Sure?", "sub": "entropy in bits\nlesson 6", "color": IDEA_COLOR[5],
     "caption": "Entropy (6) of the router's probabilities: above 1 bit, the router is unsure, so a person decides."},
    {"label": "Escalate?", "sub": "logistic p\nlesson 5", "color": IDEA_COLOR[4],
     "caption": "Logistic regression (5) gives p(needs a person). At or above the threshold, hand over."},
    {"label": "Guardrail", "sub": "Bayes on alarms\nlesson 4", "color": IDEA_COLOR[3],
     "caption": "Bayes' rule (4): with rare attacks most alarms are false, so quarantine and review, don't just block."},
    {"label": "Budget", "sub": "regression\nlesson 7", "color": IDEA_COLOR[6],
     "caption": "Linear regression (7) predicts latency and cost from tokens, to set max_tokens and timeouts."},
    {"label": "Monitor", "sub": "PCA of embeddings\nlesson 3", "color": IDEA_COLOR[2],
     "caption": "PCA (3) plots this week's questions: new clusters and drift show where the agent needs content."},
    {"label": "Learn", "sub": "∂J, gradient descent\nlesson 8 and 9", "color": IDEA_COLOR[8],
     "caption": "Partial derivatives (8) and gradient descent (9) train the router, the classifiers and the LLM itself."},
    {"label": "Answer", "sub": "or hand over\nlab 10 puts it together", "color": C["agent"],
     "caption": "Every decision above has a number behind it that you can log, chart and tune."},
]


def agent_map():
    return story_flow("Where the nine ideas sit in one agent request",
                      "Badges are the order of the steps; each box names the lesson its maths comes from", AGENT_MAP, per_row=5, seconds_per_stage=2.6)


PICTURES = {
    "01-cosine-similarity.svg": cosine_picture,
    "02-nearest-neighbours.svg": knn_picture,
    "03-pca-projection.svg": pca_picture,
    "04-bayes-rule.svg": bayes_picture,
    "05-logistic-regression.svg": logistic_picture,
    "06-binary-entropy.svg": entropy_picture,
    "07-linear-regression.svg": linreg_picture,
    "08-partial-derivative.svg": partial_picture,
    "09-gradient-descent.svg": descent_picture,
    "ml-maths-poster.svg": poster,
    "ml-in-an-agent.svg": agent_map,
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
