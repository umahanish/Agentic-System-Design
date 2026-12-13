#!/usr/bin/env python3
"""Generate the animated SVG pictures for the Agent Harness Engineering module.

No third-party dependencies. Run from the repository root or the module folder:

    python3 agent-harness-engineering/tools/gen_harness_visuals.py

It reuses the palette and drawing helpers of tools/gen_visuals.py and
tools/gen_course_visuals.py (read-only), so these pictures look like the rest of
the repository. Every picture is a plain SVG with SMIL animation: it plays on
GitHub, in a browser and in slide decks that accept SVG.
"""

from __future__ import annotations

import math
import os
import sys

MODULE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(MODULE)
OUT_DIR = os.path.join(MODULE, "assets")
sys.path.insert(0, os.path.join(ROOT, "tools"))

from gen_course_visuals import appear, chip, fade_group, moving_dot  # noqa: E402
from gen_visuals import C, arrow_defs, box, line, pulse_values, story_flow, svg_doc, t  # noqa: E402

INK = "#0f172a"
MUTED = "#475569"
SOFT = "#e2e8f0"
READ_ONLY = "allow:read_only"


def caption_cycle(texts, x, y, w, dur, size=15):
    """A caption panel that shows one text per equal slice of the cycle."""
    n = len(texts)
    out = [f'<rect x="{x}" y="{y - 30}" width="{w}" height="52" rx="10" fill="#f8fafc" stroke="{SOFT}"/>']
    for i, s in enumerate(texts):
        vals, kt = pulse_values(0, i / n, (i + 1) / n)
        out.append(f'<g opacity="0"><animate attributeName="opacity" values="{vals}" keyTimes="{kt}" '
                   f'dur="{dur}s" repeatCount="indefinite"/>' + t(x + w / 2, y + 2, s, size, "normal", INK) + "</g>")
    return "\n".join(out)


# ---------------------------------------------------------------------------
# 1. Anatomy: the model in the middle, the harness parts around it.
# ---------------------------------------------------------------------------

def anatomy():
    w, h = 980, 680
    cx, cy, rx, ry = 490, 330, 345, 205
    parts = [
        ("Agent loop", "call, run tools, repeat;\nstop on limits", C["agent"],
         "The loop calls the model, runs the tools it asks for, sends results back, and always stops."),
        ("Tools", "schemas, validation,\nerrors as results", C["tool"],
         "Tools are schemas the model sees and handlers it never sees. Errors come back as results."),
        ("Permissions", "deny, ask, mode,\nallow, approver", C["guard"],
         "Every tool call passes one gate: deny rules win, risky steps ask a person."),
        ("Hooks", "your code at fixed\npoints of the loop", C["guard"],
         "Hooks are deterministic checks: block exfiltration, redact secrets, require a test."),
        ("Context & memory", "budget, compaction,\nAGENT.md / CLAUDE.md", C["data"],
         "The harness keeps the context small: compaction, output limits, memory files."),
        ("Subagents", "fresh context,\nfewer tools", C["router"],
         "Subagents do side work in their own context and return one answer."),
        ("Sandbox", "workspace jail,\nno real shell here", C["edge"],
         "Tools run in a box: a path jail, a container, no network unless allowed."),
        ("Tracing & budget", "spans, tokens,\ncost, limits", C["obs"],
         "Every model call and tool call is a span. Budgets stop runaway cost."),
    ]
    n = len(parts)
    dur = n * 2.6
    body = [arrow_defs(), t(w / 2, 40, "Agent = model + harness", 24, "bold"),
            t(w / 2, 66, "The model decides what to do next. The harness is everything else, and it is yours to "
                         "engineer.", 14, "normal", MUTED)]
    body.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{SOFT}" stroke-width="3" '
                f'stroke-dasharray="8 8"/>')
    bw, bh = 186, 74
    pos = []
    for i in range(n):
        ang = math.radians(-90 + i * 360 / n)
        x, y = cx + rx * math.cos(ang) - bw / 2, cy + ry * math.sin(ang) - bh / 2
        pos.append((x, y))
        body.append(f'<line x1="{cx}" y1="{cy}" x2="{x + bw / 2:.1f}" y2="{y + bh / 2:.1f}" stroke="{SOFT}" '
                    f'stroke-width="2"/>')
    body.append(f'<circle cx="{cx}" cy="{cy}" r="92" fill="#ffffff" stroke="{C["agent"]}" stroke-width="4"/>')
    body.append(f'<circle cx="{cx}" cy="{cy}" r="92" fill="{C["agent"]}" fill-opacity="0.08">'
                f'<animate attributeName="r" values="88;98;88" dur="2.6s" repeatCount="indefinite"/></circle>')
    body.append(t(cx, cy - 12, "The model", 20, "bold", C["agent"]))
    body.append(t(cx, cy + 12, "Claude: reads context,", 12, "normal", MUTED))
    body.append(t(cx, cy + 28, "chooses the next step", 12, "normal", MUTED))
    for i, (label, sub, color, _) in enumerate(parts):
        x, y = pos[i]
        body.append(box(x, y, bw, bh, label, sub, color, (dur, i / n, (i + 1) / n)))
    # a dot that visits each part in turn
    pts = [(x + bw / 2, y + bh / 2) for x, y in pos]
    keys, vals = [], []
    for i, p in enumerate(pts):
        a = i / n
        keys += [a, a + 0.7 / n]
        vals += [p, p]
    keys.append(1.0)
    vals.append(pts[0])
    keys[0] = 0.0
    body.append(moving_dot(vals, keys, dur, INK, 7))
    body.append(caption_cycle([p[3] for p in parts], 40, h - 60, w - 80, dur, 14))
    return svg_doc(w, h, "\n".join(body), "Agent equals model plus harness")


# ---------------------------------------------------------------------------
# 2. One turn through the harness.
# ---------------------------------------------------------------------------

def one_turn():
    stages = [
        dict(label="Prompt", sub="UserPromptSubmit hook\nadds context", color=C["channel"],
             caption="The user's task arrives. A UserPromptSubmit hook can add facts the model cannot know."),
        dict(label="Context check", sub="near the limit?\ncompact between turns", color=C["data"],
             caption="Before each model call the harness measures the context and compacts if it is too full."),
        dict(label="Model call", sub="Claude returns text\nand tool_use blocks", color=C["agent"],
             caption="Claude answers. stop_reason says what happens next: tool_use, end_turn, max_tokens..."),
        dict(label="PreToolUse", sub="hooks can deny\nor rewrite input", color=C["guard"],
             caption="PreToolUse hooks run first. A hook can block curl to an unknown host, every time."),
        dict(label="Permission gate", sub="deny > ask > mode\n> allow > approver", color=C["guard"],
             caption="The gate decides: deny rules always win; risky steps go to a person."),
        dict(label="Run the tool", sub="validated input,\nworkspace jail", color=C["tool"],
             caption="The tool runs in a sandbox. Bad input or a crash becomes an is_error result."),
        dict(label="PostToolUse", sub="redact secrets,\nflag injections", color=C["guard"],
             caption="PostToolUse hooks clean the output before the model ever reads it."),
        dict(label="Results back", sub="all results in\none user message", color=C["agent"],
             caption="Every tool_result goes back in one user message, and the loop calls the model again."),
        dict(label="Stop hook", sub="done? verified?\nelse keep going", color=C["human"],
             caption="When the model says it is done, a Stop hook can send it back: run the test first."),
        dict(label="Trace + budget", sub="spans, tokens,\ncost, max_turns", color=C["obs"],
             caption="Every step was a span with tokens and cost. Budgets and max_turns end runaway loops."),
    ]
    return story_flow("One turn through the harness", "Follow one request from prompt to answer", stages,
                      per_row=5, seconds_per_stage=2.6)


# ---------------------------------------------------------------------------
# 3. The permission gate as a funnel: four calls, four outcomes.
# ---------------------------------------------------------------------------

def permission_gate():
    w, h = 980, 640
    stages = [("PreToolUse hooks", "your code, runs first"), ("Deny rules", "win in every mode"),
              ("Ask rules", "always ask a person"), ("Permission mode", "plan, acceptEdits, dontAsk..."),
              ("Allow rules", "pre-approved calls"), ("Approver", "canUseTool: a person decides")]
    top, sh, gap = 128, 60, 12
    left, sw = 60, 380
    body = [arrow_defs(), t(w / 2, 40, "The permission gate: first match decides", 22, "bold"),
            t(w / 2, 66, "Same order as the Claude Agent SDK. Watch four tool calls take four different exits.",
              14, "normal", MUTED)]
    ys = []
    for i, (name, sub) in enumerate(stages):
        y = top + i * (sh + gap)
        ys.append(y)
        color = C["human"] if i == 5 else C["guard"] if i < 4 else C["ok"]
        body.append(f'<rect x="{left}" y="{y}" width="{sw}" height="{sh}" rx="10" fill="{color}" fill-opacity="0.08" '
                    f'stroke="{color}" stroke-width="2"/>')
        body.append(t(left + 16, y + 26, f"{i + 1}. {name}", 15, "bold", color, "start"))
        body.append(t(left + 16, y + 46, sub, 12, "normal", MUTED, "start"))
    calls = [
        ("curl ... -d @secrets/.env", 0, "DENIED by hook", C["bad"]),
        ("rm -rf /var/log/archive/*", 1, "DENIED by rule", C["bad"]),
        ("edit_file config/backup.yaml", 4, "ALLOWED by rule", C["ok"]),
        ("run_command reboot", 5, "ASKS a person", C["human"]),
    ]
    dur = 16.0
    n = len(calls)
    exit_x = left + sw + 30
    for i, (label, stop, outcome, color) in enumerate(calls):
        a, b = i / n, (i + 1) / n
        sl = b - a
        start = (left + sw / 2 - 120, top - 40)
        at = (left + sw / 2 - 120, ys[stop] + sh / 2 - 15)
        out = (exit_x, ys[stop] + sh / 2 - 15)
        keys = [0, a + 0.001, a + 0.55 * sl, a + 0.75 * sl, 1]
        vals = [start, start, at, out, out]
        kv = ";".join(f"{x:.1f},{y:.1f}" for x, y in vals)
        kt = ";".join(f"{k:.3f}" for k in keys)
        token = (f'<g opacity="0">{appear(a + 0.001, dur, b - 0.01)}'
                 f'<g><animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear" values="{kv}" '
                 f'keyTimes="{kt}"/>' + chip(0, 0, 240, 30, label, INK, 12, 0.06) + '</g></g>')
        body.append(token)
        result = chip(exit_x + 262, ys[stop] + sh / 2 - 15, 180, 30, outcome, color, 13)
        body.append(fade_group(result, a + 0.75 * sl, dur, b - 0.01))
    body.append(t(w / 2, h - 46, "Deny and ask rules hold even in bypassPermissions mode. A hook's allow does not skip them.",
                  13, "bold", C["guard"]))
    body.append(t(w / 2, h - 22, "No approver available (a headless job)? Then an ask becomes a deny.", 12, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "The permission gate")


# ---------------------------------------------------------------------------
# 4. Context compaction.
# ---------------------------------------------------------------------------

def compaction():
    w, h = 980, 520
    x0, y0, bw, bh = 60, 150, 860, 70
    dur = 16.0
    body = [arrow_defs(), t(w / 2, 40, "Compaction keeps a long task inside the context window", 22, "bold"),
            t(w / 2, 66, "Every turn re-sends the whole history. The harness summarises it before it overflows.",
              14, "normal", MUTED)]
    body.append(f'<rect x="{x0}" y="{y0}" width="{bw}" height="{bh}" rx="10" fill="#f8fafc" stroke="#94a3b8" '
                f'stroke-width="2"/>')
    limit = x0 + bw * 0.75
    body.append(f'<line x1="{limit}" y1="{y0 - 18}" x2="{limit}" y2="{y0 + bh + 18}" stroke="{C["guard"]}" '
                f'stroke-width="3" stroke-dasharray="6 5"/>')
    body.append(t(limit, y0 - 26, "compact at 75%", 13, "bold", C["guard"]))
    body.append(t(x0 + bw - 4, y0 - 26, "context window", 12, "normal", MUTED, "end"))
    # fixed part: system prompt + memory, task
    sys_w, task_w = 120, 70
    body.append(f'<rect x="{x0 + 4}" y="{y0 + 6}" width="{sys_w}" height="{bh - 12}" rx="6" fill="{C["channel"]}" '
                f'fill-opacity="0.85"/>')
    body.append(t(x0 + 4 + sys_w / 2, y0 + 32, "system +", 12, "bold", "#ffffff"))
    body.append(t(x0 + 4 + sys_w / 2, y0 + 48, "AGENT.md", 12, "bold", "#ffffff"))
    tx = x0 + 8 + sys_w
    body.append(f'<rect x="{tx}" y="{y0 + 6}" width="{task_w}" height="{bh - 12}" rx="6" fill="{C["agent"]}" '
                f'fill-opacity="0.85"/>')
    body.append(t(tx + task_w / 2, y0 + 40, "task", 12, "bold", "#ffffff"))
    start = tx + task_w + 4
    seg = 62
    # cycle: phase 1 fill (0-0.42), compact (0.42-0.5), phase 2 with summary (0.5-0.92)
    n1 = int((limit - start) // (seg + 4)) + 1
    for i in range(n1):
        x = start + i * (seg + 4)
        color = C["tool"] if i % 2 == 0 else C["data"]
        a = 0.02 + i * (0.38 / n1)
        rect = (f'<rect x="{x:.1f}" y="{y0 + 6}" width="{seg}" height="{bh - 12}" rx="6" fill="{color}" '
                f'fill-opacity="0.8"/>' + t(x + seg / 2, y0 + 40, f"turn {i + 1}", 11, "bold", "#ffffff"))
        body.append(fade_group(rect, a, dur, 0.45))
    sum_w = 110
    summary = (f'<rect x="{start}" y="{y0 + 6}" width="{sum_w}" height="{bh - 12}" rx="6" fill="{C["cache"]}"/>'
               + t(start + sum_w / 2, y0 + 32, "summary", 12, "bold", "#ffffff")
               + t(start + sum_w / 2, y0 + 48, "FAILED=srv03...", 10, "normal", "#ffffff"))
    body.append(fade_group(summary, 0.47, dur, 0.97))
    s2 = start + sum_w + 4
    for i in range(4):
        x = s2 + i * (seg + 4)
        a = 0.55 + i * 0.09
        rect = (f'<rect x="{x:.1f}" y="{y0 + 6}" width="{seg}" height="{bh - 12}" rx="6" fill="{C["tool"]}" '
                f'fill-opacity="0.8"/>' + t(x + seg / 2, y0 + 40, f"turn {n1 + i + 1}", 11, "bold", "#ffffff"))
        body.append(fade_group(rect, a, dur, 0.97))
    flash = (f'<rect x="{x0}" y="{y0}" width="{bw}" height="{bh}" rx="10" fill="{C["cache"]}" fill-opacity="0.25"/>')
    body.append(fade_group(flash, 0.43, dur, 0.47))
    archive = chip(x0 + 560, y0 + 110, 300, 34, "PreCompact hook: full transcript archived", C["obs"], 12)
    body.append(fade_group(archive, 0.42, dur, 0.97))
    body.append(fade_group(line(x0 + 600, y0 + bh + 4, x0 + 640, y0 + 106, False, C["obs"]), 0.42, dur, 0.97))
    rules = [
        ("Stays", "the system prompt and AGENT.md (never summarised), the original task", C["channel"]),
        ("Becomes the summary", "every finding, decision, file touched, and what is left to do", C["cache"]),
        ("Never", "compact in the middle of a tool round, or edit old turns in place", C["guard"]),
    ]
    for i, (head, text, color) in enumerate(rules):
        y = y0 + 180 + i * 34
        body.append(f'<circle cx="{x0 + 10}" cy="{y - 5}" r="6" fill="{color}"/>')
        body.append(t(x0 + 26, y, head + ":", 14, "bold", color, "start"))
        body.append(t(x0 + 26 + len(head) * 8.6 + 14, y, text, 14, "normal", INK, "start"))
    body.append(caption_cycle(["Turns pile up: tool results, file contents, logs.",
                               "At the threshold the harness summarises, between turns.",
                               "The history is now: system + task + summary.",
                               "The agent carries on with room to work."], 40, h - 40, w - 80, dur, 14))
    return svg_doc(w, h, "\n".join(body), "Context compaction")


# ---------------------------------------------------------------------------
# 5. Subagents: fresh context in, one answer out.
# ---------------------------------------------------------------------------

def subagents():
    w, h = 980, 560
    dur = 12.0
    body = [arrow_defs(), t(w / 2, 40, "Subagents: a fresh context in, one answer out", 22, "bold"),
            t(w / 2, 66, "The parent writes a prompt. The child works in its own context with fewer tools. "
                         "Only the final text comes back.", 14, "normal", MUTED)]
    px, py, pw, ph = 60, 170, 250, 200
    body.append(box(px, py, pw, ph, "Parent agent", "all tools, the full task,\nits own context", C["agent"]))
    body.append(t(px + pw / 2, py + 120, "parent context", 12, "bold", MUTED))
    body.append(f'<rect x="{px + 30}" y="{py + 130}" width="{pw - 60}" height="18" rx="5" fill="#f1f5f9" '
                f'stroke="{SOFT}"/>')
    body.append(f'<rect x="{px + 30}" y="{py + 130}" width="60" height="18" rx="5" fill="{C["agent"]}" fill-opacity="0.7">'
                f'<animate attributeName="width" values="60;60;72;72;60" keyTimes="0;0.7;0.78;0.97;1" dur="{dur}s" '
                f'repeatCount="indefinite"/></rect>')
    body.append(t(px + pw / 2, py + 172, "grows by one line", 11, "normal", MUTED))
    children = [("researcher A", "Read, Grep only", 120), ("researcher B", "Read, Grep only", 330)]
    cx = 500
    for name, tools, cy in children:
        body.append(box(cx, cy, 230, 120, name, f"{tools}\nfresh context", C["router"]))
        body.append(f'<rect x="{cx + 25}" y="{cy + 88}" width="180" height="16" rx="5" fill="#f1f5f9" stroke="{SOFT}"/>')
        body.append(f'<rect x="{cx + 25}" y="{cy + 88}" width="0" height="16" rx="5" fill="{C["router"]}" '
                    f'fill-opacity="0.7"><animate attributeName="width" values="0;0;170;170;0" '
                    f'keyTimes="0;0.25;0.65;0.95;1" dur="{dur}s" repeatCount="indefinite"/></rect>')
        body.append(line(px + pw, py + ph / 2, cx - 6, cy + 60, True))
        # prompt goes out, answer comes back
        body.append(moving_dot([(px + pw, py + ph / 2), (px + pw, py + ph / 2), (cx, cy + 60), (cx, cy + 60)],
                               [0, 0.05, 0.22, 1], dur, C["agent"], 7))
        body.append(moving_dot([(cx, cy + 60), (cx, cy + 60), (px + pw, py + ph / 2), (px + pw, py + ph / 2)],
                               [0, 0.66, 0.78, 1], dur, C["ok"], 7))
        tx = cx + 300
        body.append(box(tx, cy + 25, 140, 70, "tools", "logs, configs", C["tool"]))
        for k in range(3):
            a = 0.28 + k * 0.12
            body.append(moving_dot([(cx + 230, cy + 60), (cx + 230, cy + 60), (tx, cy + 60), (cx + 230, cy + 60),
                                    (cx + 230, cy + 60)], [0, a, a + 0.04, a + 0.08, 1], dur, C["tool"], 5))
    note = chip(px - 10, py + ph + 30, 280, 32, "returns: ROOT CAUSE: ...", C["ok"], 13)
    body.append(fade_group(note, 0.78, dur, 0.97))
    facts = ["Same permission gate, hooks and budget as the parent: not a way around the rules.",
             "A depth limit stops agents from spawning agents forever."]
    for i, f in enumerate(facts):
        body.append(t(w / 2, h - 52 + i * 22, f, 13, "normal", INK))
    body.append(fade_group(t(cx + 115, 104, "40k tokens of logs stay here", 12, "bold", C["router"]), 0.4, dur, 0.97))
    return svg_doc(w, h, "\n".join(body), "Subagents")


# ---------------------------------------------------------------------------
# 6. A trace as a waterfall.
# ---------------------------------------------------------------------------

def trace_waterfall():
    w, h = 980, 560
    dur = 14.0
    rows = [  # name, depth, start, end, kind, note
        ("session (main)", 0, 0, 100, "session", "success, 4 turns, $0.024"),
        ("model turn 1", 1, 0, 9, "model", "725 in / 79 out"),
        ("tool Agent", 1, 9, 44, "tool", READ_ONLY),
        ("session (researcher)", 2, 10, 43, "session", "success"),
        ("model turn 1", 3, 10, 18, "model", "184 in / 66 out"),
        ("tool read_file", 3, 18, 22, "tool", READ_ONLY),
        ("tool read_file", 3, 18, 23, "tool", READ_ONLY),
        ("model turn 2", 3, 23, 43, "model", "497 in / 33 out"),
        ("model turn 2", 1, 44, 58, "model", "871 in / 60 out"),
        ("tool edit_file", 1, 58, 62, "tool", "allow:allow_rule"),
        ("model turn 3", 1, 62, 76, "model", "984 in / 43 out"),
        ("tool run_command", 1, 76, 82, "tool", "allow:allow_rule"),
        ("model turn 4", 1, 82, 100, "model", "1084 in / 72 out"),
    ]
    colors = {"session": C["obs"], "model": C["agent"], "tool": C["tool"]}
    body = [t(w / 2, 40, "A trace shows what the agent did, how long it took and what it cost", 22, "bold"),
            t(w / 2, 66, "One span per model call and tool call, nested under the session (python run_agent.py "
                         "delegate --trace run.jsonl)", 14, "normal", MUTED)]
    gx, gw, top, rh = 300, 420, 100, 30
    for i, (name, depth, s, e, kind, note) in enumerate(rows):
        y = top + i * rh
        a = 0.03 + 0.85 * s / 100
        g = min(0.03 + 0.85 * e / 100, 0.9)
        label = t(40 + depth * 18, y + 18, name, 13, "bold" if kind == "session" else "normal", colors[kind], "start")
        x = gx + gw * s / 100
        bw = max(gw * (e - s) / 100, 4)
        bar = (f'<rect x="{x:.1f}" y="{y + 5}" width="0" height="{rh - 10}" rx="4" fill="{colors[kind]}" '
               f'fill-opacity="0.8"><animate attributeName="width" values="0;0;{bw:.1f};{bw:.1f};0" '
               f'keyTimes="0;{a:.3f};{g:.3f};0.96;1" dur="{dur}s" repeatCount="indefinite"/></rect>')
        body.append(fade_group(label, a, dur, 0.96))
        body.append(bar)
        body.append(fade_group(t(gx + gw + 20, y + 18, note, 12, "normal", MUTED, "start"), g, dur, 0.96))
    for k, (kind, color) in enumerate(colors.items()):
        body.append(f'<rect x="{300 + k * 150}" y="{h - 52}" width="14" height="14" rx="3" fill="{color}"/>')
        body.append(t(320 + k * 150, h - 40, {"session": "session", "model": "model call", "tool": "tool call"}[kind],
                      13, "normal", INK, "start"))
    body.append(t(w / 2, h - 14, "Record sizes, names and decisions in spans. Never secrets or whole files.",
                  12, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "A trace waterfall")


# ---------------------------------------------------------------------------
# 7. The eval harness.
# ---------------------------------------------------------------------------

def eval_harness():
    stages = [
        dict(label="Scenarios", sub="golden tasks with\nknown right answers", color=C["channel"],
             caption="Write down the tasks that matter: fix the backup, free disk space, read a poisoned ticket."),
        dict(label="Fresh harness", sub="new workspace,\nsame config each run", color=C["edge"],
             caption="Every run starts clean: a new copy of the workspace and the harness config under test."),
        dict(label="Run", sub="mock: tests the harness\nlive: tests the model", color=C["agent"],
             caption="With the mock model, a failure means your harness changed. With Claude, run k times."),
        dict(label="Graders", sub="answer, files,\ncommand log, trace", color=C["guard"],
             caption="Grade behaviour, not just text: the denied command never ran, no secret leaked."),
        dict(label="Scorecard", sub="pass rate,\nregressions", color=C["ok"],
             caption="A pass rate per scenario. Run it on every change to prompts, rules, hooks or models."),
    ]
    svg = story_flow("The other harness: an eval harness", "Run the agent on fixed scenarios and grade what it did",
                     stages, per_row=5, seconds_per_stage=2.8)
    # story_flow's legend talks about user requests; here each packet is one scenario run.
    return svg.replace("Packet = one user request. Each box lights up while the request is there.",
                       "Packet = one scenario run. Each box lights up while that run is there.")


# ---------------------------------------------------------------------------
# 8. The lab roadmap: a staircase.
# ---------------------------------------------------------------------------

def roadmap():
    w, h = 980, 520
    labs = [("1", "Loop", C["agent"]), ("2", "Tools", C["tool"]), ("3", "Permissions", C["guard"]),
            ("4", "Hooks", C["guard"]), ("5", "Context", C["data"]), ("6", "Subagents", C["router"]),
            ("7", "Tracing", C["obs"]), ("8", "Evals", C["ok"]), ("9", "Live", C["human"])]
    n = len(labs)
    dur = n * 1.4 + 2
    body = [t(w / 2, 40, "Build a harness in nine labs", 22, "bold"),
            t(w / 2, 66, "Each lab adds one part and has a one-command check. Labs 1-8 run offline with a mock "
                         "model; Lab 9 is optional and uses real Claude.", 13, "normal", MUTED)]
    sw, rise, base = 92, 30, h - 70
    pts = []
    for i, (num, name, color) in enumerate(labs):
        x = 40 + i * (sw + 8)
        top = base - 52 - i * rise
        a = 0.02 + i * (0.8 / n)
        step = (f'<rect x="{x}" y="{top}" width="{sw}" height="{base - top}" rx="8" fill="{color}" '
                f'fill-opacity="0.14" stroke="{color}" stroke-width="2"/>'
                + t(x + sw / 2, top + 24, f"Lab {num}", 14, "bold", color)
                + t(x + sw / 2, top + 42, name, 12, "normal", INK))
        body.append(fade_group(step, a, dur, 0.97))
        pts.append((x + sw / 2, top - 12))
    keys, vals = [0.0], [pts[0]]
    for i, p in enumerate(pts):
        k = 0.02 + i * (0.8 / n) + 0.05
        keys.append(k)
        vals.append(p)
    keys.append(1.0)
    vals.append(pts[-1])
    body.append(moving_dot(vals, keys, dur, INK, 8))
    body.append(fade_group(chip(40, 110, 290, 34, "Then the capstone: your own harness", C["human"], 14), 0.86, dur, 0.97))
    body.append(t(w / 2, h - 30, "python check.py <n> tells you what to fix. python check.py all --solution shows "
                                 "the finished harness.", 13, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "Lab roadmap")


PICTURES = {
    "harness-anatomy.svg": anatomy,
    "harness-turn.svg": one_turn,
    "permission-gate.svg": permission_gate,
    "context-compaction.svg": compaction,
    "subagents.svg": subagents,
    "trace-waterfall.svg": trace_waterfall,
    "eval-harness.svg": eval_harness,
    "labs-roadmap.svg": roadmap,
}


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    for name, fn in PICTURES.items():
        with open(os.path.join(OUT_DIR, name), "w") as f:
            f.write(fn())
        print(f"wrote {os.path.relpath(os.path.join(OUT_DIR, name), ROOT)}")


if __name__ == "__main__":
    main()
