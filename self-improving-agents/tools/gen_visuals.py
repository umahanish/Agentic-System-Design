#!/usr/bin/env python3
"""
Generate the animated SVG pictures for the Self-Improving Agents module
(self-improving-agents/assets/).

No third-party dependencies. Run from the repository root:

    python3 self-improving-agents/tools/gen_visuals.py

It reuses the drawing helpers and colour palette from tools/gen_visuals.py,
tools/gen_course_visuals.py and ml-foundations/tools/gen_visuals.py (read-only),
so these pictures match the rest of the repository. Every number on a picture is computed from the lab engine in
self-improving-agents/labs/sia, so a picture changes when you change the data.
"""

from __future__ import annotations

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.dirname(MODULE)
OUT_DIR = os.path.join(MODULE, "assets")
LABS = os.path.join(MODULE, "labs")
sys.path.insert(0, os.path.join(ROOT, "tools"))

from gen_visuals import C, story_flow, svg_doc, t  # noqa: E402
from gen_course_visuals import GREY, INK, MUTED, appear, arrow_defs  # noqa: E402

# The chart helpers (Panel, hbars, picture, ...) are shared with the Machine Learning Foundations module,
# so both modules' pictures look the same. Load them by path, under their own name.
_spec = importlib.util.spec_from_file_location(
    "mlf_gen_visuals", os.path.join(ROOT, "ml-foundations", "tools", "gen_visuals.py"))
_mlf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mlf)
sys.path.insert(0, LABS)  # after the shared module, so `sia` is this module's engine

from sia import budget, evolve, horizon, memory, repair, sampling, search, select, verify  # noqa: E402
from sia.data import (CHAT, GENOME_START, LONG_TASKS, PAIRWISE, REWARD, STEPS, TASKS, TREE,  # noqa: E402
                      VERIFIERS)

DUR, GRID, IDEA_COLOR = _mlf.DUR, _mlf.GRID, _mlf.IDEA_COLOR
Panel, lt, path_length, dot, seg, later = _mlf.Panel, _mlf.lt, _mlf.path_length, _mlf.dot, _mlf.seg, _mlf.later
hbars, short, side_panel, para, picture = _mlf.hbars, _mlf.short, _mlf.side_panel, _mlf.para, _mlf.picture

UNIT_TESTS = "unit tests"
ANY_RIGHT, VOTE, CHECKED_VOTE = "some attempt right", "majority vote", "vote among passing"
NEUTRAL = "#94a3b8"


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


def difficulty_color(p):
    if p < 0.05:
        return C["guard"]
    if p < 0.2:
        return C["tool"]
    return C["agent"]


def coverage_picture():
    p = Panel(90, 100, 450, 360, (0, 6), (0, 1))
    out = [p.axes((), [0, 0.25, 0.5, 0.75, 1.0], "attempts k (doubling)", "coverage", "{:g}")]
    for i in range(7):
        out.extend([f'<line x1="{p.px(i):.1f}" y1="{p.y}" x2="{p.px(i):.1f}" y2="{p.y + p.h}" stroke="{GRID}"/>',
                    t(p.px(i), p.y + p.h + 18, str(2 ** i), 12, "normal", GREY)])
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
                  difficulty_color,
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
    colors = {"coverage": NEUTRAL, "vote": C["guard"], "check": C["data"]}
    rows = []
    for tk in shown:
        r = select.selection_rates(tk, 64, VERIFIERS[UNIT_TESTS], trials=150)
        for key, label in (("coverage", ANY_RIGHT), ("vote", VOTE), ("check", CHECKED_VOTE)):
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
                                               (VOTE, colors["vote"]), (CHECKED_VOTE, colors["check"])])]
    return picture(2, "Choosing the answer", "pick = vote among the attempts that pass a check", "\n".join(out), "\n".join(side),
                   "Majority vote fails on a popular mistake. A strict check closes most of the gap; a loose one barely helps.")


# ---------------------------------------------------------------------------
# 3. Weak verifiers
# ---------------------------------------------------------------------------

def result_color(ok):
    if ok is None:
        return NEUTRAL
    return C["data"] if ok else C["guard"]


def belief_walk():
    """P(right) after each check in turn, starting from a 30% prior: [(label, probability, passed)]."""
    results = [("start (prior)", None), (UNIT_TESTS, True), ("type check", True), ("LLM judge", False), ("reward model", True)]
    z, rows = verify.log_odds(0.3), []
    for name, ok in results:
        label = name
        if ok is not None:
            v = VERIFIERS[name]
            z += verify.weight(v["tpr"], v["fpr"], ok)
            label = f"{name}: {'pass' if ok else 'FAIL'}"
        rows.append((label, verify.prob(z), ok))
    return rows


def step_boxes(side_x, side_y, sw):
    bad = verify.first_bad_step([s for _, s in STEPS], 0.5)
    out = []
    for i, (text, score) in enumerate(STEPS):
        yy = side_y + 66 + i * 50
        color = C["guard"] if i == bad else C["data"]
        opacity = 0.16 if i == bad else 0.06
        out.append(later(f'<rect x="{side_x + 18}" y="{yy - 16}" width="{sw - 36}" height="40" rx="8" '
                         f'fill="{color}" fill-opacity="{opacity}" stroke="{color}"/>'
                         + t(side_x + 30, yy, f"{i + 1}. {short(text, 44)}", 11, "normal", INK, "start")
                         + t(side_x + sw - 30, yy + 16, f"step score {score:.2f}", 11, "bold", color, "end"),
                         0.45 + i * 0.06))
    return out


def verifier_picture():
    rows = belief_walk()
    out = [t(300, 112, "One candidate answer, four weak checks", 14, "bold", INK),
           hbars(40, 140, 520, rows, 1.0, result_color,
                 label_w=190, bar_h=26, gap=16, timing=(0.05, 0.08), fmt="{:.0%}", size=13),
           para(60, 380, "Each result adds log(tpr / fpr) if it passes, log((1 − tpr) / (1 − fpr)) if it fails. "
                "The type check passes almost everything, so its pass adds little. The LLM judge's fail "
                "lowers the belief but does not overturn two strong passes.", 70, 13, MUTED)]
    side_x, side_y, sw, sh = 600, 96, 320, 400
    side = [side_panel(side_x, side_y, sw, sh, "Check the steps, not just the end", C["human"])]
    side.extend(step_boxes(side_x, side_y, sw))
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
    out.extend([grow_line(p, blind, NEUTRAL, 0.05), grow_line(p, fb, C["agent"], 0.2)])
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


def node_color(node, greedy_end, beam_end):
    if node == beam_end:
        return C["data"]
    if node in (greedy_end, "disable TLS check"):
        return C["guard"]
    return C["agent"]


def tree_node(node, x, y, est, color):
    """One box of the plan tree: its name, and its estimate or, for a leaf, its checked reward."""
    sub = ""
    if node in REWARD:
        sub = f"reward {REWARD[node]:.2f}"
    elif node in est:
        sub = f"est {est[node]:.2f}"
    out = (f'<rect x="{x - 58:.1f}" y="{y - 20:.1f}" width="116" height="40" rx="9" fill="#ffffff" '
           f'stroke="{color}" stroke-width="1.5"/>' + t(x, y - 3, short(node, 20), 11, "bold", INK))
    return out + (t(x, y + 13, sub, 11, "normal", color) if sub else "")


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
        out.append(tree_node(node, x, y, est, node_color(node, greedy[-1], beam[-1])))
    out.extend([
        later(legend(60, 470, [("greedy: follows the best guess, reward 0.10", C["guard"])]), 0.12),
        later(legend(500, 470, [("beam, width 2: keeps two plans open, reward 1.00", C["data"])]), 0.45),
    ])
    return picture(5, "Planning as search", "keep the best w plans at every depth", "\n".join(out), "",
                   "A value model's guess picks where to look; a final check picks what to do. 'disable TLS check' scores high but fails it.")


# ---------------------------------------------------------------------------
# 6. Self-improvement loops
# ---------------------------------------------------------------------------

def strict_color(name):
    return C["data"] if name == UNIT_TESTS else "#cbd5e1"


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
            hbars(side_x + 14, side_y + 116, sw - 20, rows, 1.0, strict_color,
                  label_w=110, bar_h=22, gap=14, timing=(0.6, 0.05), fmt="{:.0%}"),
            para(side_x + 22, side_y + sh - 70, "A loop learns from what its check lets through. A loose check teaches mistakes.", 40, 12, INK)]
    return picture(6, "Self-improvement loops", "generate → evaluate → keep the best → repeat", "\n".join(out), "\n".join(side),
                   "The loop optimises whatever the evaluator rewards (Goodhart). Hold out a human-graded set it never sees.")


# ---------------------------------------------------------------------------
# 7. Memory for agents
# ---------------------------------------------------------------------------

ROLE_COLOR = {"system": NEUTRAL, "agent": C["agent"], "user": C["tool"]}


def memory_picture():
    history, question = CHAT[:-1], CHAT[-1]
    _, archived = memory.fit(history, 60)
    found = memory.recall(archived, question[1])
    out = []
    cx, ax, top, bw = 60, 480, 120, 400
    out.extend([t(cx + bw / 2 - 40, top - 14, "Working context (budget 60 tokens)", 14, "bold", C["agent"]),
                t(ax + bw / 2 - 40, top - 14, "Archive (paged out)", 14, "bold", GREY)])
    y = top
    for i, (role, text) in enumerate(history):
        h = 24
        gone = (role, text) in archived
        color = ROLE_COLOR[role]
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
            hbars(side_x + 14, side_y + 116, sw - 20, rows, 120, lambda n: C["agent"] if n.endswith("2026") else NEUTRAL,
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


# ---------------------------------------------------------------------------
# The one-page poster: a small version of each lesson's picture
# ---------------------------------------------------------------------------

def tile_panel(p, xr, yr):
    return Panel(p.x, p.y, p.w, p.h, xr, yr, small=True)


def tile_coverage(p):
    q = tile_panel(p, (0, 6), (0, 1.05))
    out = [q.axes(range(7), [0, 0.5, 1])]
    for i, (pr, color) in enumerate(P_SHOWN):
        out.append(grow_line(q, [(j / 4, sampling.coverage(pr, 2 ** (j / 4))) for j in range(25)], color, 0.05 + i * 0.1))
    return "\n".join(out)


def tile_selection(p):
    t7 = next(tk for tk in TASKS if tk["id"] == "T7")
    r = select.selection_rates(t7, 64, VERIFIERS[UNIT_TESTS], trials=150)
    rows = [(ANY_RIGHT, r["coverage"], "coverage"), (VOTE, r["vote"], "vote"),
            (CHECKED_VOTE, r["check"], "check")]
    colors = {"coverage": NEUTRAL, "vote": C["guard"], "check": C["data"]}
    return (t(p.x, p.y + 10, "T7, 64 attempts", 12, "bold", INK, "start")
            + hbars(p.x - 6, p.y + 26, p.w + 6, rows, 1.0, lambda k: colors[k], label_w=136, bar_h=22, gap=14,
                    timing=(0.1, 0.1), fmt="{:.0%}", size=12))


def tile_verifiers(p):
    return hbars(p.x - 6, p.y, p.w + 6, belief_walk(), 1.0, result_color, label_w=136, bar_h=18, gap=7,
                 timing=(0.1, 0.08), fmt="{:.0%}", size=11)


def tile_feedback(p):
    q = tile_panel(p, (0, 6), (0, 1.05))
    return "\n".join([q.axes(range(7), [0, 0.5, 1]),
                      grow_line(q, [(r, repair.success_after(0.25, 0.25, r)) for r in range(7)], NEUTRAL, 0.05),
                      grow_line(q, [(r, repair.success_after(0.25, 0.35, r)) for r in range(7)], C["agent"], 0.25)])


def tile_search(p):
    pos, n = tree_layout()
    depth = max(d for _, d in pos.values())
    xy = {k: (p.x + (v[0] + 0.5) * p.w / n, p.y + 8 + v[1] * (p.h - 16) / depth) for k, v in pos.items()}
    greedy, _ = search.greedy(TREE, "start")
    beam, _ = search.beam(TREE, "start", 2, REWARD)
    out = [seg(*xy[a], *xy[c], "#cbd5e1", 2) for a, kids in TREE.items() for c, _ in kids]
    for path, color, a in ((greedy, C["guard"], 0.1), (beam, C["data"], 0.4)):
        out.extend(seg(*xy[u], *xy[v], color, 4, a=a) for u, v in zip(path, path[1:]))
    out.extend(dot(x, y, 6, node_color(k, greedy[-1], beam[-1])) for k, (x, y) in xy.items())
    return "\n".join(out)


def tile_improve(p):
    hist = evolve.evolve(GENOME_START, evolve.lazy_judge)
    q = tile_panel(p, (1, len(hist)), (-1, 8))
    return "\n".join([q.axes(range(1, len(hist) + 1), range(0, 9, 4)),
                      grow_line(q, [(i + 1, evolve.lazy_judge(g)) for i, g in enumerate(hist)], C["router"], 0.05),
                      grow_line(q, [(i + 1, evolve.true_quality(g)) for i, g in enumerate(hist)], C["human"], 0.3)])


def tile_memory(p):
    history = CHAT[:-1]
    _, archived = memory.fit(history, 60)
    found = memory.recall(archived, CHAT[-1][1])
    bw, bh = p.w / 2 - 12, (p.h - 22) / len(history)
    out = [t(p.x, p.y + 10, "working context", 11, "bold", C["agent"], "start"),
           t(p.x + bw + 24, p.y + 10, "archive", 11, "bold", GREY, "start")]
    p = Panel(p.x, p.y + 20, p.w, p.h - 20, (0, 1), (0, 1), small=True)
    for i, msg in enumerate(history):
        y = p.y + i * bh
        color = ROLE_COLOR[msg[0]]
        if msg in archived:
            j = archived.index(msg)
            a = 0.15 + j * 0.05
            hl = C["data"] if msg in found else color
            out.append(f'<g>{appear(0.0, DUR, a)}<rect x="{p.x}" y="{y:.1f}" width="{bw:.1f}" height="{bh - 3:.1f}" '
                       f'rx="3" fill="{color}" fill-opacity="0.25"/></g>')
            out.append(later(f'<rect x="{p.x + bw + 24:.1f}" y="{p.y + j * bh:.1f}" width="{bw:.1f}" '
                             f'height="{bh - 3:.1f}" rx="3" fill="{hl}" fill-opacity="0.35"/>', a))
        else:
            out.append(f'<rect x="{p.x}" y="{y:.1f}" width="{bw:.1f}" height="{bh - 3:.1f}" rx="3" '
                       f'fill="{color}" fill-opacity="0.25"/>')
    return "\n".join(out)


def tile_horizon(p):
    q = tile_panel(p, (0, 100), (0, 1.05))
    out = [q.axes(range(0, 101, 25), [0, 0.5, 1])]
    for i, (ps, color) in enumerate(((0.99, C["data"]), (0.95, C["tool"]), (0.90, C["guard"]))):
        out.append(grow_line(q, [(n, horizon.chain_success(ps, n)) for n in range(0, 101, 2)], color, 0.05 + i * 0.1))
    return "\n".join(out)


POSTER = [
    ("Repeated sampling", "1 − (1 − p)^k", "Retries and parallel attempts", tile_coverage),
    ("Choosing the answer", CHECKED_VOTE, "A strict check beats the vote", tile_selection),
    ("Weak verifiers", "log-odds += log(TPR/FPR)", "Weigh each check; check steps", tile_verifiers),
    ("Learning from feedback", "1 − (1 − p₀)(1 − q)^r", "Repair with the error, then stop", tile_feedback),
    ("Planning as search", "keep the best w plans", "Search plans, let a check pick", tile_search),
    ("Self-improvement loops", "generate → evaluate → keep", "Guard against reward hacking", tile_improve),
    ("Memory for agents", "context ≤ budget", "Pin, page out, recall", tile_memory),
    ("Long-horizon tasks", "P(all n steps) = pⁿ", "Grade whole tasks", tile_horizon),
]


def poster():
    cw, ch, gap, top, left = 330, 300, 18, 96, 30
    w = left * 2 + cw * 4 + gap * 3
    h = top + ch * 2 + gap + 50
    body = [arrow_defs(),
            t(w / 2, 46, "Self-improving agents: how an agent gets better answers while it runs", 26, "bold"),
            t(w / 2, 76, "Eight ideas from Stanford CS329A, one picture each. Every chart is computed by the lab code.",
              15, "normal", MUTED)]
    for i, (name, formula, use, draw) in enumerate(POSTER):
        r, c = divmod(i, 4)
        x, y = left + c * (cw + gap), top + r * (ch + gap)
        color = IDEA_COLOR[i]
        body.extend([
            f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="14" fill="#ffffff" stroke="{GRID}" stroke-width="1.5"/>',
            f'<circle cx="{x + 26}" cy="{y + 28}" r="14" fill="{color}"/>',
            t(x + 26, y + 33, str(i + 1), 14, "bold", "#ffffff"),
            t(x + 48, y + 34, name, 17, "bold", INK, "start"),
            t(x + cw / 2, y + 60, formula, 14, "normal", MUTED),
            draw(Panel(x + 22, y + 76, cw - 44, ch - 132, (0, 1), (0, 1), small=True)),
            f'<rect x="{x + 12}" y="{y + ch - 44}" width="{cw - 24}" height="32" rx="8" fill="{color}" fill-opacity="0.10"/>',
            t(x + cw / 2, y + ch - 23, use, 13, "bold", color),
        ])
    body.append(t(w / 2, h - 18, "Lessons: self-improving-agents/lessons · Labs: self-improving-agents/labs · "
                  "Regenerate: python3 self-improving-agents/tools/gen_visuals.py", 13, "normal", GREY))
    return svg_doc(w, h, "\n".join(body), "Self-improving agents: eight ideas, one picture each")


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
    "self-improving-poster.svg": poster,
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
