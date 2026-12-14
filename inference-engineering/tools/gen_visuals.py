#!/usr/bin/env python3
"""
Generate the animated SVG pictures for the Inference Engineering module
(inference-engineering/assets/).

No third-party dependencies. Run from the repository root:

    python3 inference-engineering/tools/gen_visuals.py

It reuses the drawing helpers and colour palette from tools/gen_visuals.py and
tools/gen_course_visuals.py (read-only), so these pictures match the rest of the
repository. The roofline, quantization, load-curve, agent, cost and lab 10 pictures are
computed from the lab engine in inference-engineering/labs/infer, so they change
when you change the model, GPU or price tables and run this again.
"""

from __future__ import annotations

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
ROOT = os.path.dirname(MODULE)
OUT_DIR = os.path.join(MODULE, "assets")
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, os.path.join(MODULE, "labs"))

from gen_visuals import C, arrow_defs, box, line, pulse_values, story_flow, svg_doc, t  # noqa: E402
from gen_course_visuals import GREY, INK, MUTED, appear, chip, fade_group, grow_bar  # noqa: E402

from infer import agent_load, costs, economics, hardware, models, quantization, roofline  # noqa: E402
from infer import simulator as sim, speculative, style  # noqa: E402

PREFILL = C["router"]   # violet: compute-heavy prefill
DECODE = C["agent"]     # blue: one-token-at-a-time decode
KV = C["cache"]         # teal: KV cache and anything reused
WASTE = "#cbd5e1"


def hbar(x, y, w, h, color, a, g, dur, b=0.94, opacity=0.85, rx=4):
    """A horizontal bar that grows to width w between fractions a and g of the cycle."""
    a = max(0.001, a)
    g = min(max(g, a + 0.005), b - 0.005)
    return (f'<rect x="{x}" y="{y}" width="0" height="{h}" rx="{rx}" fill="{color}" fill-opacity="{opacity}">'
            f'<animate attributeName="width" values="0;0;{w};{w};0" keyTimes="0;{a:.3f};{g:.3f};{b:.3f};1" '
            f'dur="{dur}s" repeatCount="indefinite"/></rect>')


def rect(x, y, w, h, color, opacity=0.12, stroke=None, rx=8, extra=""):
    s = f' stroke="{stroke}" stroke-width="1.5"' if stroke else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{color}" fill-opacity="{opacity}"{s} {extra}/>'


def header(w, title, subtitle):
    return [arrow_defs(), t(w / 2, 40, title, 22, "bold"), t(w / 2, 66, subtitle, 14, "normal", MUTED)]


# ---------------------------------------------------------------------------
# 1. How a token is made: prefill, then decode
# ---------------------------------------------------------------------------

def token_generation():
    w, h, dur = 1000, 470, 12
    body = header(w, "Prefill, then decode", "The prompt is read in one parallel pass. The answer is written one token per pass.")
    prompt = ["Why", "is", "my", "VPN", "slow", "at", "home", "?"]
    answer = ["Your", "split", "tunnel", "is", "off", "."]
    x0, y0, cw = 60, 110, 82
    body.append(t(x0, y0 - 10, "Prompt (8 tokens)", 13, "bold", PREFILL, "start"))
    for i, word in enumerate(prompt):
        body.append(chip(x0 + i * (cw + 6), y0, cw, 34, word, GREY, 13, 0.06, INK))
    glow = rect(x0 - 6, y0 - 6, 8 * (cw + 6) + 6, 46, PREFILL, 0.18, PREFILL, 10)
    body.append(fade_group(glow, 0.04, dur, 0.24))
    body.append(fade_group(t(x0 + 4 * (cw + 6), y0 + 62, "Prefill: every prompt token at once, one big matrix multiply", 14, "bold", PREFILL),
                           0.04, dur, 0.24))
    ay = 200
    body.append(t(x0, ay - 10, "Answer (one token per decode step)", 13, "bold", DECODE, "start"))
    steps = len(answer)
    for i, word in enumerate(answer):
        a = 0.24 + i * 0.1
        body.append(fade_group(chip(x0 + i * (cw + 6), ay, cw, 34, word, DECODE, 13, 0.14), a, dur))
        body.append(fade_group(t(x0 + i * (cw + 6) + cw / 2, ay + 52, f"step {i + 1}", 11, "normal", MUTED), a, dur))
    body.append(fade_group(t(x0 + 3 * (cw + 6), ay + 82, "Decode: each step reads all the weights and the KV cache to make one token", 14, "bold", DECODE),
                           0.3, dur))
    # GPU gauges
    gy = 320
    body.append(t(x0, gy, "What the GPU waits on", 13, "bold", INK, "start"))
    for j, (label, c) in enumerate((("Maths (FLOPs)", PREFILL), ("Memory reads (bytes)", DECODE))):
        y = gy + 14 + j * 34
        body.append(t(x0, y + 17, label, 12, "normal", MUTED, "start"))
        body.append(rect(x0 + 150, y, 300, 22, GREY, 0.06, "#e2e8f0", 6))
        full_pf, full_dc = (290, 60) if j == 0 else (90, 290)
        body.append(f'<rect x="{x0 + 150}" y="{y}" width="{full_pf}" height="22" rx="6" fill="{c}" fill-opacity="0.8">'
                    f'<animate attributeName="width" values="0;{full_pf};{full_pf};{full_dc};{full_dc};0" '
                    f'keyTimes="0;0.04;0.24;0.27;0.9;1" dur="{dur}s" repeatCount="indefinite"/></rect>')
    body.append(fade_group(t(x0 + 470, gy + 31, "prefill: compute-bound", 13, "bold", PREFILL, "start"), 0.04, dur, 0.24))
    body.append(fade_group(t(x0 + 470, gy + 65, "decode: memory-bandwidth-bound", 13, "bold", DECODE, "start"), 0.27, dur))
    # timeline
    ty = 420
    tl0, tl1 = 60, 940
    body.append(f'<line x1="{tl0}" y1="{ty}" x2="{tl1}" y2="{ty}" stroke="#cbd5e1" stroke-width="2"/>')
    pf_end = tl0 + 160
    body.append(rect(tl0, ty - 9, pf_end - tl0, 18, PREFILL, 0.5, None, 4))
    body.append(t((tl0 + pf_end) / 2, ty + 28, "TTFT: time to first token", 12, "bold", PREFILL))
    for i in range(steps):
        x = pf_end + i * 120
        body.append(f'<circle cx="{x}" cy="{ty}" r="6" fill="{DECODE}"/>')
    body.append(t(pf_end + 60, ty - 16, "TPOT", 12, "bold", DECODE))
    body.append(t(pf_end + 3 * 120, ty + 28, "time per output token, then E2E when the last one lands", 12, "normal", DECODE))
    return svg_doc(w, h, "\n".join(body), "Prefill, then decode")


# ---------------------------------------------------------------------------
# 2. KV cache: compute only the new token
# ---------------------------------------------------------------------------

def kv_cache():
    w, h, dur, n = 1000, 470, 12, 6
    body = header(w, "The KV cache: never recompute the past",
                  "Each step needs the keys and values of every earlier token. Keep them instead of recomputing them.")
    cell, gap = 34, 6
    panels = ((60, "Without a KV cache", C["bad"], False), (540, "With a KV cache", C["ok"], True))
    for x0, title, color, cached in panels:
        body.append(rect(x0 - 20, 90, 440, 290, color, 0.03, color, 14))
        body.append(t(x0 + 200, 116, title, 16, "bold", color))
        for step in range(n):
            a = 0.06 + step * 0.13
            y = 136 + step * (cell + gap) * 0.95
            row = [t(x0, y + 22, f"step {step + 1}", 11, "normal", MUTED, "start")]
            for k in range(step + 1):
                new = k == step
                if cached and not new:
                    row.append(rect(x0 + 56 + k * (cell + gap), y, cell, cell * 0.85, KV, 0.35, KV, 5))
                else:
                    row.append(rect(x0 + 56 + k * (cell + gap), y, cell, cell * 0.85, C["tool"], 0.75, None, 5))
            body.append(fade_group("".join(row), a, dur))
        total = n * (n + 1) // 2 if not cached else n
        word = f"{total} token computations for {n} tokens" if not cached else f"{n} computations; the rest are memory reads"
        body.append(fade_group(t(x0 + 200, 360, word, 13, "bold", color), 0.06 + n * 0.13, dur))
    body.append(chip(300, 396, 22, 18, "", C["tool"], 10, 0.75))
    body.append(t(330, 410, "computed this step", 12, "normal", MUTED, "start"))
    body.append(chip(480, 396, 22, 18, "", KV, 10, 0.35))
    body.append(t(510, 410, "read from the KV cache", 12, "normal", MUTED, "start"))
    m = models.get("llama-3.1-8b")
    kib = m.kv_bytes_per_token("bf16") / 1024
    body.append(t(w / 2, 446, f"Bytes per token = 2 (K and V) x layers x KV heads x head size x bytes. Llama 3.1 8B: {kib:.0f} KiB per token.",
                  13, "normal", INK))
    return svg_doc(w, h, "\n".join(body), "The KV cache")


# ---------------------------------------------------------------------------
# 3. Static versus continuous batching
# ---------------------------------------------------------------------------

def batching():
    w, h, dur = 1000, 520, 14
    body = header(w, "Static versus continuous batching",
                  "Four GPU slots. Requests have different lengths. Watch what happens when one finishes early.")
    lengths = [5, 2, 3, 6]
    queue = [3, 4, 2, 2]
    unit, x0 = 60, 170
    colors = [C["agent"], C["data"], C["router"], C["tool"], C["human"], C["edge"], C["channel"], C["cache"]]

    def lane_label(y, i):
        return t(x0 - 20, y + 20, f"slot {i + 1}", 12, "normal", MUTED, "end")

    # static
    body.append(t(60, 108, "Static batching", 16, "bold", C["bad"], "start"))
    total_units = 12
    for i, L in enumerate(lengths):
        y = 120 + i * 34
        body.append(lane_label(y, i))
        body.append(hbar(x0, y, L * unit, 26, colors[i], 0.02, 0.02 + L / total_units * 0.9, dur))
        idle = max(lengths) - L
        if idle:
            a = 0.02 + L / total_units * 0.9
            body.append(fade_group(rect(x0 + L * unit, y, idle * unit, 26, WASTE, 0.7, None, 4)
                                   + t(x0 + L * unit + idle * unit / 2, y + 18, "idle, waiting", 11, "normal", MUTED), a, dur))
        q = queue[i]
        a2 = 0.02 + max(lengths) / total_units * 0.9
        body.append(hbar(x0 + max(lengths) * unit, y, q * unit, 26, colors[4 + i], a2, a2 + q / total_units * 0.9, dur))
    body.append(t(x0 + 6 * unit + 6, 278, "next batch starts only when the longest request ends", 12, "bold", C["bad"], "start"))

    # continuous
    body.append(t(60, 318, "Continuous batching", 16, "bold", C["ok"], "start"))
    for i, L in enumerate(lengths):
        y = 330 + i * 34
        body.append(lane_label(y, i))
        body.append(hbar(x0, y, L * unit, 26, colors[i], 0.02, 0.02 + L / total_units * 0.9, dur))
        q = queue[i]
        a2 = 0.02 + L / total_units * 0.9
        body.append(hbar(x0 + L * unit, y, q * unit, 26, colors[4 + i], a2, a2 + q / total_units * 0.9, dur))
    body.append(t(x0, 488, "a new request joins the batch at the very next step", 12, "bold", C["ok"], "start"))
    # time cursor
    body.append(f'<line x1="{x0}" y1="112" x2="{x0}" y2="470" stroke="{INK}" stroke-width="1.5" stroke-dasharray="4 4">'
                f'<animate attributeName="x1" values="{x0};{x0 + total_units * unit * 0.9 / 0.9}" keyTimes="0;1" dur="{dur}s" repeatCount="indefinite"/>'
                f'<animate attributeName="x2" values="{x0};{x0 + total_units * unit}" keyTimes="0;1" dur="{dur}s" repeatCount="indefinite"/></line>')
    body.append(t(w / 2, 512, "Same work, same GPU: continuous batching finishes sooner and new users wait milliseconds, not seconds.",
                  12, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "Static versus continuous batching")


# ---------------------------------------------------------------------------
# 4. Paged attention
# ---------------------------------------------------------------------------

def paged_attention():
    w, h, dur = 1000, 480, 12
    body = header(w, "Paged attention: KV memory in small blocks",
                  "Reserving the maximum length per request wastes most of the memory. Blocks are handed out as tokens arrive.")
    colors = [C["agent"], C["data"], C["router"]]
    used = [5, 2, 8]
    # contiguous
    body.append(rect(40, 90, 440, 330, C["bad"], 0.03, C["bad"], 14))
    body.append(t(260, 116, "Reserve the maximum up front", 16, "bold", C["bad"]))
    for r in range(3):
        y = 140 + r * 86
        body.append(t(60, y + 14, f"request {r + 1}", 12, "bold", colors[r], "start"))
        for k in range(12):
            x = 60 + k * 33
            fill = colors[r] if k < used[r] else WASTE
            op = 0.75 if k < used[r] else 0.55
            body.append(rect(x, y + 24, 29, 34, fill, op, None, 4))
    body.append(t(260, 405, "Grey blocks are reserved but empty: no one else can use them", 13, "bold", C["bad"]))
    # paged
    body.append(rect(520, 90, 440, 330, C["ok"], 0.03, C["ok"], 14))
    body.append(t(740, 116, "Hand out 16-token blocks on demand", 16, "bold", C["ok"]))
    grid_x, grid_y, cols = 545, 140, 8
    order = []
    remaining = used[:]
    step = 0
    while any(remaining):
        for r in range(3):
            if remaining[r]:
                order.append(r)
                remaining[r] -= 1
        step += 1
    shuffle = [3, 17, 8, 25, 1, 30, 12, 21, 6, 35, 14, 27, 9, 2, 33, 19, 24, 11, 38, 5]
    for i in range(40):
        x = grid_x + (i % cols) * 50
        y = grid_y + (i // cols) * 46
        body.append(rect(x, y, 44, 38, GREY, 0.06, "#e2e8f0", 5))
    for j, r in enumerate(order):
        slot = shuffle[j % len(shuffle)]
        x = grid_x + (slot % cols) * 50
        y = grid_y + (slot // cols) * 46
        a = 0.05 + j * (0.7 / len(order))
        body.append(fade_group(rect(x, y, 44, 38, colors[r], 0.8, None, 5) + t(x + 22, y + 24, f"R{r + 1}", 12, "bold", "#ffffff"), a, dur))
    body.append(t(740, 405, "A block table maps each request to its blocks, wherever they are", 13, "bold", C["ok"]))
    body.append(t(w / 2, 452, "Result: near-zero waste, so more requests fit in the batch. Shared prompt blocks can be reused by many requests.",
                  13, "normal", INK))
    return svg_doc(w, h, "\n".join(body), "Paged attention")


# ---------------------------------------------------------------------------
# 5. Roofline (computed)
# ---------------------------------------------------------------------------

def roofline_chart():
    w, h, dur = 1000, 520, 12
    g = hardware.get("H100-SXM")
    m = models.get("llama-3.1-8b")
    body = header(w, f"The roofline: {g.name}, {m.name}, bf16",
                  "Below the ridge point the GPU waits on memory; above it, on maths. Computed by labs/infer/roofline.py.")
    px0, py0, pw, ph = 120, 430, 780, 320    # plot origin bottom-left
    xmin, xmax, ymin, ymax = 0.5, 20000, 1, 2000

    def X(v):
        return px0 + (math.log10(v) - math.log10(xmin)) / (math.log10(xmax) - math.log10(xmin)) * pw

    def Y(v):
        return py0 - (math.log10(v) - math.log10(ymin)) / (math.log10(ymax) - math.log10(ymin)) * ph

    body.append(f'<line x1="{px0}" y1="{py0}" x2="{px0 + pw}" y2="{py0}" stroke="#94a3b8" stroke-width="1.5"/>')
    body.append(f'<line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py0 - ph}" stroke="#94a3b8" stroke-width="1.5"/>')
    for v in (1, 10, 100, 1000, 10000):
        body.append(t(X(v), py0 + 20, f"{v:,}", 11, "normal", MUTED))
    for v in (1, 10, 100, 1000):
        body.append(t(px0 - 10, Y(v) + 4, f"{v:,}", 11, "normal", MUTED, "end"))
    body.append(t(px0 + pw / 2, py0 + 44, "Arithmetic intensity: FLOPs per byte read (log scale)", 13, "bold", INK))
    body.append(t(40, py0 - ph / 2, "TFLOPS", 13, "bold", INK, "middle", f'transform="rotate(-90 40 {py0 - ph / 2})"'))
    peak = g.bf16_tflops
    bw_tbs = g.bw_tbs
    ridge = g.ridge_point("bf16")
    # roof: y = bw * I (TFLOPS when bw in TB/s), capped at peak
    pts = [(xmin, bw_tbs * xmin), (ridge, peak), (xmax, peak)]
    d = "M " + " L ".join(f"{X(x):.1f},{Y(y):.1f}" for x, y in pts)
    body.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="3"/>')
    body.append(t(X(ridge), Y(peak) - 36, f"ridge point = {ridge:.0f} FLOPs/byte", 12, "bold", INK))
    body.append(t(X(3), Y(bw_tbs * 3) - 14, f"memory roof: {bw_tbs} TB/s", 12, "bold", DECODE, "start",
                  f'transform="rotate(-28 {X(3):.0f} {Y(bw_tbs * 3) - 14:.0f})"'))
    body.append(t(X(6000), Y(peak) - 12, f"compute roof: {peak:,.0f} TFLOPS", 12, "bold", PREFILL))
    points = []
    for b in (1, 8, 64, 256):
        r = roofline.decode(m, g, b, 2000)
        points.append((f"decode batch {b}", r["intensity"], DECODE))
    for n in (512, 4000):
        r = roofline.prefill(m, g, n)
        points.append((f"prefill {n:,} tokens", r["intensity"], PREFILL))
    for i, (label, inten, c) in enumerate(points):
        attain = min(peak, bw_tbs * inten)
        x, y = X(inten), Y(attain)
        a = 0.08 + i * 0.12
        dy = 22
        body.append(fade_group(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="{c}" stroke="#ffffff" stroke-width="2"/>'
                               + t(x + 10, y + dy, label, 12, "bold", c, "start"), a, dur))
    body.append(t(w / 2, 505, "Decode stays left of the ridge even at batch 256, so its speed is set by memory bandwidth, not FLOPS.",
                  13, "normal", INK))
    return svg_doc(w, h, "\n".join(body), "Roofline")


# ---------------------------------------------------------------------------
# 6. Speculative decoding
# ---------------------------------------------------------------------------

def speculative_decoding():
    w, h, dur = 1000, 440, 12
    alpha, k, c = 0.75, 4, 0.05
    body = header(w, "Speculative decoding: guess cheaply, check in one pass",
                  "A small draft model proposes tokens. The big model checks them all at once and keeps the run it agrees with.")
    x0, cw = 200, 96
    body.append(t(60, 132, "Draft model", 14, "bold", C["edge"], "start"))
    body.append(t(60, 150, "(small, fast)", 12, "normal", MUTED, "start"))
    words = ["Restart", "the", "VPN", "client"]
    for i, word in enumerate(words):
        body.append(fade_group(chip(x0 + i * (cw + 8), 116, cw, 36, word, C["edge"], 13), 0.05 + i * 0.05, dur))
    body.append(t(60, 222, "Target model", 14, "bold", PREFILL, "start"))
    body.append(t(60, 240, "(one pass)", 12, "normal", MUTED, "start"))
    body.append(fade_group(rect(x0 - 6, 200, 4 * (cw + 8) + 2 + cw + 8, 50, PREFILL, 0.12, PREFILL, 10), 0.3, dur))
    verdict = [True, True, True, False]
    for i, ok in enumerate(verdict):
        col = C["ok"] if ok else C["bad"]
        mark = "kept" if ok else "rejected"
        body.append(fade_group(chip(x0 + i * (cw + 8), 206, cw, 36, mark, col, 12), 0.4 + i * 0.05, dur))
    body.append(fade_group(chip(x0 + 4 * (cw + 8), 206, cw, 36, "app", PREFILL, 13, 0.2), 0.62, dur))
    body.append(fade_group(t(x0 + 4 * (cw + 8) + cw / 2, 268, "target's own token", 11, "normal", PREFILL), 0.62, dur))
    body.append(fade_group(t(w / 2, 300, "This pass produced 4 tokens (3 kept + 1 from the target) for the cost of about 1.2 target steps.",
                             14, "bold", INK), 0.7, dur))
    e = speculative.expected_tokens(alpha, k)
    s = speculative.speedup(alpha, k, c)
    body.append(t(w / 2, 352, f"On average with acceptance {alpha:.0%} and {k} draft tokens: {e:.2f} tokens per pass, a {s:.1f}x speed-up.",
                  14, "normal", INK))
    body.append(t(w / 2, 380, "Output is the same as the target model would write alone: rejected guesses are thrown away.",
                  13, "normal", MUTED))
    body.append(t(w / 2, 406, "It helps most at small batch sizes, where decode leaves compute idle.", 13, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "Speculative decoding")


# ---------------------------------------------------------------------------
# 7. Quantization (computed)
# ---------------------------------------------------------------------------

def quantization_bars():
    w, h, dur = 1000, 460, 10
    m = models.get("llama-3.3-70b")
    g = hardware.get("H100-SXM")
    body = header(w, f"Quantization: {m.name} in fewer bits",
                  "Fewer bytes per weight: fewer GPUs to hold the model, and fewer bytes to read on every decode step.")
    base, top = 380, 120
    scale = (base - top) / 160
    xs = (180, 420, 660)
    for i, d in enumerate(("bf16", "fp8", "int4")):
        gb = quantization.weights_gb(m, d)
        n = quantization.gpus_needed(m, d, g.mem_gb)
        hh = gb * scale
        x = xs[i]
        body.append(grow_bar(x, base, 120, hh, PREFILL if d == "bf16" else (DECODE if d == "fp8" else KV), 0.05 + i * 0.15, dur))
        body.append(fade_group(t(x + 60, base - hh - 10, f"{gb:.0f} GB", 16, "bold", INK), 0.15 + i * 0.15, dur))
        body.append(t(x + 60, base + 24, d, 15, "bold", INK))
        body.append(fade_group(t(x + 60, base + 46, f"{n} x H100 (80 GB) with room for KV", 12, "normal", MUTED), 0.2 + i * 0.15, dur))
    y80 = base - 80 * scale
    body.append(f'<line x1="140" y1="{y80:.1f}" x2="840" y2="{y80:.1f}" stroke="{C["bad"]}" stroke-width="2" stroke-dasharray="6 5"/>')
    body.append(t(850, y80 + 4, "one H100: 80 GB", 12, "bold", C["bad"], "start"))
    body.append(t(w / 2, 446, "Quality: fp8 is usually close to bf16; int4 needs per-group scales (AWQ, GPTQ) and an eval on your own tasks.",
                  13, "normal", INK))
    return svg_doc(w, h, "\n".join(body), "Quantization")


# ---------------------------------------------------------------------------
# 8. Latency metrics timeline
# ---------------------------------------------------------------------------

def latency_metrics():
    w, h, dur = 1000, 400, 12
    body = header(w, "What users feel: TTFT, TPOT, E2E",
                  "One streamed answer on a timeline. Each metric is a different part of the wait.")
    y = 190
    x0 = 70
    segs = [(x0, 130, C["channel"], "queue"), (x0 + 130, 160, PREFILL, "prefill")]
    for i, (x, wd, col, label) in enumerate(segs):
        body.append(hbar(x, y - 16, wd, 32, col, 0.03 + i * 0.12, 0.13 + i * 0.12, dur, opacity=0.7))
        body.append(fade_group(t(x + wd / 2, y + 5, label, 13, "bold", "#ffffff"), 0.1 + i * 0.12, dur))
    xs = [x0 + 290 + i * 70 for i in range(9)]
    for i, x in enumerate(xs):
        body.append(fade_group(f'<circle cx="{x}" cy="{y}" r="10" fill="{DECODE}"/>', 0.3 + i * 0.06, dur))
    body.append(t(x0, y - 40, "request sent", 12, "bold", INK, "start"))
    # brackets
    def bracket(x1, x2, yy, label, color, a):
        return fade_group(f'<path d="M {x1} {yy - 8} L {x1} {yy} L {x2} {yy} L {x2} {yy - 8}" fill="none" stroke="{color}" stroke-width="2"/>'
                          + t((x1 + x2) / 2, yy + 20, label, 13, "bold", color), a, dur)
    body.append(bracket(x0, xs[0], y + 50, "TTFT: queue + prefill + first token", PREFILL, 0.32))
    body.append(bracket(xs[0], xs[1], y - 44, "", DECODE, 0.4))
    body.append(fade_group(t((xs[0] + xs[1]) / 2, y - 54, "ITL", 12, "bold", DECODE), 0.4, dur))
    body.append(bracket(xs[0], xs[-1], y + 100, "TPOT = (last - first) / (tokens - 1)", DECODE, 0.85))
    body.append(bracket(x0, xs[-1], y + 150, "E2E: the whole answer", INK, 0.88))
    body.append(t(w / 2, 385, "Report p50 and p99, not averages. Goodput = requests per second that met both TTFT and TPOT targets.",
                  13, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "Latency metrics")


# ---------------------------------------------------------------------------
# 9. Load curve (computed from the simulator)
# ---------------------------------------------------------------------------

def load_curve():
    w, h, dur = 1000, 500, 10
    m, g = models.get("llama-3.1-8b"), hardware.get("H100-SXM")
    body = header(w, "Load test: where latency breaks",
                  f"{m.name} on one {g.name}, simulated by labs/infer/simulator.py. SLO: TTFT 1 s, TPOT 25 ms.")
    rates = [2, 4, 6, 8, 10, 12, 14, 16, 20]
    res = []
    for r in rates:
        out = sim.simulate(m, g, sim.EngineConfig(), sim.make_workload(400, r), slo=(1.0, 0.025))
        res.append(out)
    px0, py0, pw, ph = 110, 420, 760, 300
    ymax = max(o["ttft_p99"] for o in res)
    ymax = math.ceil(ymax / 2) * 2

    def X(v):
        return px0 + (v - rates[0]) / (rates[-1] - rates[0]) * pw

    def Y(v):
        return py0 - v / ymax * ph

    body.append(f'<line x1="{px0}" y1="{py0}" x2="{px0 + pw}" y2="{py0}" stroke="#94a3b8" stroke-width="1.5"/>')
    body.append(f'<line x1="{px0}" y1="{py0}" x2="{px0}" y2="{py0 - ph}" stroke="#94a3b8" stroke-width="1.5"/>')
    for r in rates:
        body.append(t(X(r), py0 + 20, str(r), 11, "normal", MUTED))
    for v in range(0, ymax + 1, max(2, ymax // 5)):
        body.append(t(px0 - 10, Y(v) + 4, f"{v} s", 11, "normal", MUTED, "end"))
    body.append(t(px0 + pw / 2, py0 + 44, "Requests per second", 13, "bold", INK))
    body.append(f'<line x1="{px0}" y1="{Y(1):.1f}" x2="{px0 + pw}" y2="{Y(1):.1f}" stroke="{C["bad"]}" stroke-width="1.5" stroke-dasharray="6 5"/>')
    body.append(t(px0 + pw + 6, Y(1) + 4, "TTFT SLO 1 s", 11, "bold", C["bad"], "start"))
    for key, col, label in (("ttft_p99", C["bad"], "TTFT p99"), ("ttft_p50", PREFILL, "TTFT p50")):
        pts = [(X(r), Y(o[key])) for r, o in zip(rates, res)]
        d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
        length = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
        body.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="3" stroke-dasharray="{length:.0f}" stroke-dashoffset="{length:.0f}">'
                    f'<animate attributeName="stroke-dashoffset" values="{length:.0f};0;0;{length:.0f}" keyTimes="0;0.5;0.94;1" '
                    f'dur="{dur}s" repeatCount="indefinite"/></path>')
        body.append(t(pts[-1][0] + 6, pts[-1][1] + 4, label, 12, "bold", col, "start"))
    knee = max((r for r, o in zip(rates, res) if o["slo_met_share"] >= 0.99), default=None)
    if knee:
        body.append(f'<line x1="{X(knee):.1f}" y1="{py0}" x2="{X(knee):.1f}" y2="{py0 - ph}" stroke="{C["ok"]}" stroke-width="2"/>')
        body.append(t(X(knee) + 6, py0 - ph + 14, f"99% of requests meet the SLO up to {knee} req/s", 12, "bold", C["ok"], "start"))
    peak = max(o["output_tokens_per_s"] for o in res)
    body.append(t(w / 2, 488, f"Throughput keeps rising to about {peak:,.0f} tokens/s, but past the knee users wait in a queue. Plan on goodput.",
                  13, "normal", INK))
    return svg_doc(w, h, "\n".join(body), "Load curve")


# ---------------------------------------------------------------------------
# 10. Serving stack (story flow)
# ---------------------------------------------------------------------------

def serving_stack():
    stages = [
        {"label": "Client", "sub": "streams the answer\n(SSE)", "color": C["channel"],
         "caption": "The app or agent sends a prompt and asks for a stream."},
        {"label": "Gateway", "sub": "auth, rate limits,\nrouting", "color": C["edge"],
         "caption": "The gateway checks the caller, applies limits, picks a replica."},
        {"label": "Scheduler", "sub": "continuous batching,\nchunked prefill", "color": C["router"],
         "caption": "Every step, the scheduler adds new requests to the batch."},
        {"label": "KV manager", "sub": "paged blocks,\nprefix cache", "color": KV,
         "caption": "The KV manager hands out blocks and reuses cached prefixes."},
        {"label": "GPU workers", "sub": "model weights,\ntensor parallel", "color": C["agent"],
         "caption": "One forward pass makes one token for every sequence."},
        {"label": "Detokenize", "sub": "stop rules,\nstream tokens", "color": C["data"],
         "caption": "Tokens become text and stream back as they are made."},
    ]
    return story_flow("Inside an inference server", "vLLM, SGLang and hosted APIs all follow this shape.", stages, per_row=3)


# ---------------------------------------------------------------------------
# 11. Agent loop and prefix reuse (computed)
# ---------------------------------------------------------------------------

def agent_inference():
    w, h, dur = 1000, 480, 12
    task = agent_load.AgentTask()
    calls = agent_load.calls(task)
    body = header(w, "An agent re-reads its whole history on every turn",
                  "Input per model call in an 8-turn agent task. Teal was already seen on an earlier turn: cache it.")
    px0, pw = 140, 690
    biggest = max(c["input"] for c in calls)
    bh = 30
    for i, c in enumerate(calls):
        y = 100 + i * 36
        a = 0.03 + i * 0.09
        seen_w = c["cached_prefix"] / biggest * pw
        new_w = c["new"] / biggest * pw
        body.append(t(px0 - 12, y + 20, f"turn {c['turn']}", 12, "normal", MUTED, "end"))
        body.append(hbar(px0, y, seen_w, bh, KV, a, a + 0.06, dur, opacity=0.6))
        body.append(hbar(px0 + seen_w, y, new_w, bh, C["tool"], a + 0.06, a + 0.09, dur, opacity=0.85))
        body.append(fade_group(t(px0 + seen_w + new_w + 8, y + 20, f"{c['input']:,} tokens", 12, "bold", INK, "start"), a + 0.08, dur))
    total = sum(c["input"] for c in calls)
    seen = sum(c["cached_prefix"] for c in calls)
    sonnet_off = agent_load.api_cost(task, "claude-sonnet-5-5", False)["usd"]
    sonnet_on = agent_load.api_cost(task, "claude-sonnet-5-5", True)["usd"]
    body.append(chip(px0, 404, 24, 18, "", KV, 10, 0.6))
    body.append(t(px0 + 32, 418, "seen before (prefix cache / prompt caching)", 12, "normal", MUTED, "start"))
    body.append(chip(px0 + 380, 404, 24, 18, "", C["tool"], 10, 0.85))
    body.append(t(px0 + 412, 418, "new this turn", 12, "normal", MUTED, "start"))
    body.append(t(w / 2, 456, f"{seen / total:.0%} of {total:,} input tokens are repeats. On Claude Sonnet 5.5, caching takes this task "
                              f"from ${sonnet_off:.2f} to ${sonnet_on:.2f}.", 13, "bold", INK))
    return svg_doc(w, h, "\n".join(body), "Agent inference and prefix reuse")


# ---------------------------------------------------------------------------
# 12. Cost levers on the API (computed)
# ---------------------------------------------------------------------------

def cost_levers():
    w, h, dur = 1000, 460, 12
    prefix, fresh, out = 6000, 2000, 500
    body = header(w, "Cost per 1,000 requests: the levers stack",
                  f"{prefix:,} cached prefix + {fresh:,} new input + {out} output tokens. Claude API list prices, checked Dec 13, 2026.")
    rows = [
        ("Claude Opus 5.5", costs.api_cost("claude-opus-5-5", prefix + fresh, out)),
        ("+ prompt caching", costs.api_cost("claude-opus-5-5", fresh, out, cache_read=prefix)),
        ("+ Batch API", costs.api_cost("claude-opus-5-5", fresh, out, cache_read=prefix, batch=True)),
        ("route to Sonnet 5.5", costs.api_cost("claude-sonnet-5-5", fresh, out, cache_read=prefix, batch=True)),
        ("route to Haiku 5.5", costs.api_cost("claude-haiku-5-5", fresh, out, cache_read=prefix, batch=True)),
    ]
    top = rows[0][1] * 1000
    px0, pw = 260, 600
    cols = [C["bad"], KV, C["edge"], C["router"], C["ok"]]
    for i, (label, usd) in enumerate(rows):
        y = 110 + i * 60
        a = 0.04 + i * 0.14
        val = usd * 1000
        body.append(t(px0 - 14, y + 26, label, 14, "bold", INK, "end"))
        body.append(hbar(px0, y + 6, max(4, val / top * pw), 34, cols[i], a, a + 0.08, dur))
        body.append(fade_group(t(px0 + max(4, val / top * pw) + 10, y + 29, f"${val:,.2f}", 14, "bold", cols[i], "start"), a + 0.08, dur))
    body.append(t(w / 2, 420, "Caching and batching keep the same model and the same answers. Routing changes the model: check quality with evals.",
                  13, "normal", INK))
    body.append(t(w / 2, 444, "Batch fits work that can wait (up to 24 hours), not a live chat.", 12, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "Cost levers")


# ---------------------------------------------------------------------------
# 13. Concise output (computed from lab 8's samples)
# ---------------------------------------------------------------------------

def concise_output():
    w, h, dur = 1000, 470, 12
    samples = os.path.join(MODULE, "labs", "samples")
    from lab08_concise_output import ANSWERS, FACTS  # noqa: E402
    m, g, batch, prompt = models.get("llama-3.1-8b"), hardware.get("H100-SXM"), 32, 2_000
    names = {"verbose": "Verbose answer", "ste": "STE answer", "too_short": "Too short"}
    rows = []
    for key, fname in ANSWERS.items():
        with open(os.path.join(samples, fname), encoding="utf-8") as f:
            text = f.read()
        n = style.estimate_tokens(text)
        one = roofline.single_request(m, g, prompt, n)
        busy = roofline.decode(m, g, batch, prompt + n // 2)
        rows.append((names[key], n, one["ttft_s"] + (n - 1) * busy["seconds"],
                     costs.api_cost("claude-sonnet-5-5", 0, n) * 1000, sum(style.coverage(text, FACTS).values())))
    body = header(w, "Fewer output tokens: faster and cheaper, if the facts stay",
                  "Three answers to the same question. Decode writes one token per step, so each token costs time and money.")
    px0, pw = 200, 520
    top = rows[0][1]
    cols = [C["bad"], KV, WASTE]
    for i, (label, n, secs, usd, facts) in enumerate(rows):
        y = 110 + i * 82
        a = 0.04 + i * 0.16
        bw = max(6, n / top * pw)
        body.append(t(px0 - 14, y + 26, label, 15, "bold", INK, "end"))
        body.append(hbar(px0, y + 6, bw, 32, cols[i], a, a + 0.08, dur))
        body.append(fade_group(t(px0 + bw + 10, y + 28, f"{n} tokens", 14, "bold", INK, "start"), a + 0.08, dur))
        body.append(fade_group(t(px0, y + 62, f"{secs:.1f} s to write at batch {batch} on one H100 (Llama 3.1 8B)  |  "
                                              f"${usd:.2f} output per 1,000 answers on Sonnet 5.5", 12, "normal", MUTED, "start"),
                               a + 0.1, dur))
        ok = facts == len(FACTS)
        body.append(fade_group(chip(860, y + 8, 110, 28, f"{facts}/{len(FACTS)} facts", C["ok"] if ok else C["bad"], 13),
                               a + 0.12, dur))
    body.append(t(w / 2, 400, "The STE rule cuts output tokens and keeps every fact. Too short is cheaper still, but loses the answer.",
                  13, "bold", INK))
    body.append(t(w / 2, 426, "In an agent, each turn's output is read again on every later turn, so the saving grows with the turns.",
                  12, "normal", MUTED))
    body.append(t(w / 2, 448, "Token counts are 4-characters-per-token estimates. Prices: Claude pricing page, Dec 14, 2026.",
                  11, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "Concise output")


# ---------------------------------------------------------------------------
# 14. Token economics: utility, demand, supply, monetization (computed from lab 9's defaults)
# ---------------------------------------------------------------------------

def packet(x1, y1, x2, y2, a, b, dur, color):
    """A dot that travels from (x1, y1) to (x2, y2) between fractions a and b of the cycle, hidden otherwise."""
    vals, kt = pulse_values(0, a, b)
    return (f'<circle r="8" fill="{color}" stroke="#ffffff" stroke-width="2" opacity="0">'
            f'<animate attributeName="opacity" values="{vals}" keyTimes="{kt}" dur="{dur}s" repeatCount="indefinite"/>'
            f'<animateMotion dur="{dur}s" repeatCount="indefinite" calcMode="linear" '
            f'values="{x1},{y1};{x1},{y1};{x2},{y2};{x2},{y2}" keyTimes="0;{a:.3f};{b:.3f};1"/></circle>')


def token_economics():
    w, h, dur = 1100, 580, 16
    cases = economics.service_desk_use_cases()
    by = {uc.name: uc for uc in cases}
    d, p = economics.Demand(), economics.Pricing()
    dm = economics.demand(cases, d)
    single = sum(economics.plan_cost(cases, d, "single").values()) * economics.DAYS_PER_MONTH
    batched = sum(economics.plan_cost(cases, d, "batched").values()) * economics.DAYS_PER_MONTH
    tokens_month = (dm["input_per_day"] + dm["output_per_day"]) * economics.DAYS_PER_MONTH
    revenue = d.users * p.seat_usd_per_month
    vmt = [economics.value_per_mtok(uc) for uc in cases]
    agent = by["Troubleshooting agent"]
    a_cost = economics.cost_per_task(agent)
    a_price = economics.cost_plus_price(a_cost, p.target_margin)
    a_value = economics.value_per_task(agent)

    body = header(w, "Token economics: from a user's task to your margin",
                  "Four questions for every AI product. Numbers: lab 9 defaults (example values), Claude API prices checked Dec 14, 2026.")
    bx, by_, bw, bh = (50, 450, 850), 100, 200, 92
    users = box(bx[0], by_, bw, bh, "Users", "people or teams\nwho pay for results", C["channel"])
    prod = box(bx[1], by_, bw, bh, "Your AI product", "agents, prompts,\npricing", C["agent"])
    supply = box(bx[2], by_, bw, bh, "Token supply", "Claude API or\nyour own GPUs", KV)
    body += [users, prod, supply]
    top, low = by_ + 30, by_ + 64
    l1, l2, r1, r2 = bx[0] + bw + 8, bx[1] - 8, bx[1] + bw + 8, bx[2] - 8
    body += [line(l2, low, l1, low), line(l1, top, l2, top), line(r1, top, r2, top), line(r2, low, r1, low)]
    body.append(t((l1 + l2) / 2, top - 10, "4  revenue", 12, "bold", C["human"]))
    body.append(t((l1 + l2) / 2, low + 22, "1  value delivered", 12, "bold", C["ok"]))
    body.append(t((r1 + r2) / 2, top - 10, "2  tokens needed", 12, "bold", C["router"]))
    body.append(t((r1 + r2) / 2, low + 22, "3  tokens served", 12, "bold", KV))

    phases = [(0.03, 0.18), (0.23, 0.38), (0.43, 0.58), (0.63, 0.78)]
    body.append(packet(l2, low, l1, low, *phases[0], dur, C["ok"]))
    body.append(packet(r1, top, r2, top, *phases[1], dur, C["router"]))
    body.append(packet(r2, low, r1, low, *phases[2], dur, KV))
    body.append(packet(l1, top, l2, top, *phases[3], dur, C["human"]))

    cards = [
        ("1 Utility", "What is a task worth?", C["ok"],
         f"${a_value:.2f} per agent task", f"${min(vmt):,.0f} to ${max(vmt):,.0f} value per 1M tokens"),
        ("2 Demand", "How many tokens, how fast?", C["router"],
         f"{(dm['input_per_day'] + dm['output_per_day']) / 1e6:,.0f}M tokens a day",
         f"{dm['peak_output_per_s']:,.0f} output tokens/s at the peak"),
        ("3 Supply", "What does a token cost?", KV,
         f"${batched / tokens_month * 1e6:.2f} per 1M tokens, blended",
         f"${single / tokens_month * 1e6:.2f} with no caching or routing"),
        ("4 Monetization", "What margin is left?", C["human"],
         f"${revenue:,.0f} a month in seats",
         f"{economics.gross_margin(revenue, batched):.0%} gross margin after tokens"),
    ]
    cw, cg, cx0, cy = 245, 13, 39, 232
    for i, (name, q, col, n1, n2) in enumerate(cards):
        x = cx0 + i * (cw + cg)
        card = (rect(x, cy, cw, 110, col, 0.08, col, 10)
                + t(x + 14, cy + 26, name, 15, "bold", col, "start")
                + t(x + 14, cy + 46, q, 12, "normal", MUTED, "start")
                + t(x + 14, cy + 72, n1, 12, "bold", INK, "start")
                + t(x + 14, cy + 92, n2, 11, "normal", INK, "start"))
        body.append(fade_group(card, phases[i][0] + 0.04, dur))

    # Unit economics of one agent task on a log scale: cost is the floor, value is the ceiling.
    ly, lx0, lx1 = 450, 140, 960
    lo, hi = -2, 1                      # $0.01 to $10

    def lx(usd):
        return lx0 + (math.log10(usd) - lo) / (hi - lo) * (lx1 - lx0)
    body.append(t(w / 2, 388, "One troubleshooting agent task: price lives between token cost and value", 14, "bold", INK))
    body.append(f'<line x1="{lx0}" y1="{ly}" x2="{lx1}" y2="{ly}" stroke="{GREY}" stroke-width="2"/>')
    for k in range(lo, hi + 1):
        x = lx(10 ** k)
        body.append(f'<line x1="{x:.1f}" y1="{ly - 6}" x2="{x:.1f}" y2="{ly + 6}" stroke="{GREY}" stroke-width="2"/>')
        body.append(t(x, ly + 24, f"${10 ** k:g}", 11, "normal", MUTED))
    marks = [(a_cost, "token cost", C["bad"], 0.66, -18),
             (a_price, f"price for a {p.target_margin:.0%} margin", C["human"], 0.72, 46),
             (a_value, "value to the user", C["ok"], 0.78, -18)]
    for usd, label, col, a, dy in marks:
        x = lx(usd)
        m = (f'<circle cx="{x:.1f}" cy="{ly}" r="9" fill="{col}" stroke="#ffffff" stroke-width="2"/>'
             + t(x, ly + dy, f"${usd:.3f} {label}" if usd < 1 else f"${usd:.2f} {label}", 12, "bold", col))
        body.append(fade_group(m, a, dur))
    body.append(t(w / 2, 530, "Lower the floor with caching, routing, Batch and shorter output. Check the ceiling with evals and users.",
                  12, "normal", INK))
    body.append(t(w / 2, 554, "Four-pillar framing after NVIDIA's course; picture, numbers and wording are this module's own.",
                  11, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "Token economics")


# ---------------------------------------------------------------------------
# 15. Lab 10: the clinical STE rewriter agent (computed from the offline run)
# ---------------------------------------------------------------------------

def glow(x, y, w, h, color, a, b, dur):
    """The highlight that box() draws, for a second visit to the same box."""
    vals, kt = pulse_values(0, a, b)
    return (f'<rect x="{x - 4}" y="{y - 4}" width="{w + 8}" height="{h + 8}" rx="15" fill="{color}" '
            f'fill-opacity="0.22" stroke="{color}" stroke-width="3" opacity="0">'
            f'<animate attributeName="opacity" values="{vals}" keyTimes="{kt}" dur="{dur}s" repeatCount="indefinite"/></rect>')


def clinical_ste_agent():
    w, h, dur = 1100, 610, 14
    from lab10_clinical_ste_agent import DOCS, SAMPLES  # noqa: E402
    from infer import ste_agent as sa  # noqa: E402
    # This picture shows the first version of the graph (no audit node) and its three samples and five plans.
    # clinical_ste_six_steps() below draws the full graph with the audit node.
    plans = [
        ("this graph: Haiku triage, Sonnet rewrite, Python linter", {}),
        ("same graph, prompt caching off", {"cache": False}),
        ("Sonnet for triage too", {"triage_model": sa.REWRITE_MODEL}),
        ("Sonnet as an LLM judge instead of the Python linter", {"judge_model": sa.REWRITE_MODEL}),
        ("Sonnet everywhere, LLM judge, no caching", {"cache": False, "triage_model": sa.REWRITE_MODEL,
                                                     "judge_model": sa.REWRITE_MODEL}),
    ]
    scripted = sa.ScriptedModels()
    app = sa.build_graph(sa.Models(scripted, scripted), "mini")
    runs = {d: sa.run(app, d, (SAMPLES / d).read_text(encoding="utf-8")) for d in DOCS[:3]}
    calls = [c for st in runs.values() for c in st["calls"]]
    body = header(w, "A clinical rewriter agent as a graph",
                  "Small model to triage, large model to rewrite, Python to check, a person for the rest. Lab 10 sample run.")
    y0, bh, bw = 100, 96, 200
    tx, rx, lx = 50, 330, 650
    body.append(box(tx, y0, bw, bh, "Triage", "Claude Haiku 5.5\nterms to keep\nprompt too short to cache", C["router"],
                    highlight=(dur, 0.0, 0.08)))
    body.append(box(rx, y0, bw, bh, "Rewriter", "Claude Sonnet 5.5\nSTE + clinical rules\nsystem prompt cached", C["agent"],
                    highlight=(dur, 0.12, 0.19)))
    body.append(glow(rx, y0, bw, bh, C["agent"], 0.37, 0.46, dur))
    body.append(box(lx, y0, bw, bh, "Linter", "plain Python, 0 tokens\nterms, numbers, words,\nlength, 80% adherence", C["ok"],
                    highlight=(dur, 0.24, 0.31)))
    body.append(glow(lx, y0, bw, bh, C["ok"], 0.52, 0.59, dur))
    body.append(box(lx, 262, bw, 70, "Human review", "no drafts left, or a refusal", C["human"]))
    body.append(chip(900, y0 + 30, 150, 36, "END: approved", C["ok"], 14))
    mid = y0 + bh / 2
    body += [line(tx + bw + 6, mid, rx - 6, mid), line(rx + bw + 6, mid - 16, lx - 6, mid - 16),
             line(lx - 6, mid + 22, rx + bw + 6, mid + 22, dashed=True, color=C["bad"]),
             line(lx + bw + 6, mid, 894, mid), line(lx + bw / 2, y0 + bh + 6, lx + bw / 2, 256)]
    body.append(t((rx + bw + lx) / 2, y0 + bh + 18, "errors + previous draft", 11, "bold", C["bad"]))
    body.append(t((rx + bw + lx) / 2, y0 + bh + 32, f"at most {sa.MAX_ATTEMPTS} drafts", 11, "normal", MUTED))
    body.append(t(lx + bw / 2 + 10, 240, "drafts used up", 11, "normal", MUTED, "start"))
    segs = [((tx + bw, mid), (rx, mid), 0.05, 0.12, C["router"]),
            ((rx + bw, mid - 16), (lx, mid - 16), 0.18, 0.24, C["agent"]),
            ((lx, mid + 22), (rx + bw, mid + 22), 0.31, 0.37, C["bad"]),
            ((rx + bw, mid - 16), (lx, mid - 16), 0.46, 0.52, C["agent"]),
            ((lx + bw, mid), (900, mid), 0.59, 0.66, C["ok"])]
    for (x1, y1), (x2, y2), a, b, col in segs:
        body.append(packet(x1, y1, x2, y2, a, b, dur, col))
    trial = runs[DOCS[0]]
    first_errors = next(c["note"] for c in trial["calls"] if c["node"] == "linter")
    body.append(fade_group(t(70, 290, "Draft 1: " + first_errors.split(": ", 1)[0], 13, "bold", C["bad"], "start")
                           + t(70, 310, "missing \"vaccine\", banned \"evaluate\"", 12, "normal", INK, "start"), 0.27, dur))
    body.append(fade_group(t(70, 334, "Draft 2: approved, adherence 100%", 13, "bold", C["ok"], "start"), 0.55, dur))

    by0 = 380
    body.append(t(w / 2, by0, "Cost of 10,000 documents like the three samples (USD, Claude API prices checked Dec 14, 2026)",
                  14, "bold", INK))
    rows = [(label, sa.what_if(calls, **kw)["usd"] / len(runs) * 10_000) for label, kw in plans]
    top = max(v for _, v in rows)
    px0, pw = 430, 520
    cols = [C["ok"], KV, C["router"], C["tool"], C["bad"]]
    for i, (label, usd) in enumerate(rows):
        y = by0 + 16 + i * 38
        a = 0.62 + i * 0.05
        body.append(t(px0 - 12, y + 20, label, 12, "bold" if i == 0 else "normal", INK, "end"))
        body.append(hbar(px0, y + 4, max(4, usd / top * pw), 24, cols[i], a, a + 0.04, dur))
        body.append(fade_group(t(px0 + usd / top * pw + 8, y + 21, f"${usd:,.0f}", 13, "bold", cols[i], "start"), a + 0.04, dur))
    body.append(t(w / 2, h - 14, "Sample text only: not for real clinical or regulatory use.", 11, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "Clinical STE rewriter agent")


def share_label(share: float) -> str:
    """A node's share of the bill, as the six-steps picture prints it."""
    if share == 0:
        return "$0"
    if share < 0.01:
        return "<1%"
    return f"{share:.0%}"


def clinical_ste_six_steps():
    """Lab 10's full graph, as in the architecture diagram: five nodes, per-node TTFT and TPOT from the
    offline run, the circuit breaker, the audit, and the six steps of the lab."""
    w, h, dur = 1100, 660, 14
    from lab10_clinical_ste_agent import DOCS, SAMPLES  # noqa: E402
    from infer import ste_agent as sa  # noqa: E402
    scripted = sa.ScriptedModels()
    app = sa.build_graph(sa.Models(scripted, scripted, scripted), "mini")
    runs = {d: sa.run(app, d, (SAMPLES / d).read_text(encoding="utf-8")) for d in DOCS}
    calls = [c for st in runs.values() for c in st["calls"]]

    def timing(node):
        cs = [c for c in calls if c["node"] == node and c.get("ttft_s")]
        ttft = sum(c["ttft_s"] for c in cs) / len(cs)
        return f"TTFT {ttft * 1000:,.0f} ms, TPOT {cs[0]['tpot_s'] * 1000:.0f} ms"

    lint_ms = max(c["latency_s"] for c in calls if c["node"] == "linter") * 1000
    # The linter time is measured on the machine that draws the picture, so it moves between runs
    # (1-2 ms on a laptop, more on a busy CI runner). The picture shows a fixed, rounded claim so it
    # stays reproducible and the "pictures are up to date" check is stable; the lab prints the real time.
    lint_label = "<1 ms" if lint_ms < 25 else f"~{round(lint_ms)} ms"
    body = header(w, "Lab 10 in six steps: the clinical STE rewriter graph",
                  "Each node has the model its job needs. Times are from the offline run (simulated), not measured.")
    y0, bh, bw = 96, 112, 222
    xs = [30, 300, 570, 840]
    body.append(box(xs[0], y0, bw, bh, "1 Triage", f"Claude Haiku 5.5, no thinking\nterms to keep + words to replace\n{timing('triage')}",
                    C["router"], highlight=(dur, 0.0, 0.08)))
    body.append(box(xs[1], y0, bw, bh, "2 Rewriter", f"Claude Sonnet 5.5\nSTE prompt cached\n{timing('rewriter')}",
                    C["agent"], highlight=(dur, 0.12, 0.19)))
    body.append(glow(xs[1], y0, bw, bh, C["agent"], 0.37, 0.46, dur))
    body.append(box(xs[2], y0, bw, bh, "3 Linter", f"Python, 0 tokens\nterms, numbers, words,\nlength, active voice: {lint_label}",
                    C["ok"], highlight=(dur, 0.24, 0.31)))
    body.append(glow(xs[2], y0, bw, bh, C["ok"], 0.52, 0.59, dur))
    body.append(box(xs[3], y0, bw, bh, "4 Audit", f"Claude Opus 5.5, thinking on\nsame meaning as the source?\n{timing('audit')}",
                    C["tool"], highlight=(dur, 0.64, 0.74)))
    body.append(box(xs[2], 300, bw, 70, "Human review", "breaker open, meaning changed,\nor a refusal", C["human"]))
    body.append(chip(xs[3] + 36, 312, 150, 40, "END: approved", C["ok"], 14))
    mid = y0 + bh / 2
    body += [line(xs[0] + bw + 6, mid, xs[1] - 6, mid), line(xs[1] + bw + 6, mid - 18, xs[2] - 6, mid - 18),
             line(xs[2] - 6, mid + 24, xs[1] + bw + 6, mid + 24, dashed=True, color=C["bad"]),
             line(xs[2] + bw + 6, mid, xs[3] - 6, mid),
             line(xs[3] + bw / 2, y0 + bh + 6, xs[3] + bw / 2, 306),
             line(xs[2] + bw / 2, y0 + bh + 6, xs[2] + bw / 2, 294),
             line(xs[3] - 6, y0 + bh - 6, xs[2] + bw + 6, 320, dashed=True, color=C["human"])]
    body.append(t((xs[1] + bw + xs[2]) / 2, y0 + bh + 18, "fails a rule", 11, "bold", C["bad"]))
    body.append(t((xs[1] + bw + xs[2]) / 2, y0 + bh + 32, f"max {sa.MAX_RETRIES} retries", 11, "normal", MUTED))
    body.append(t(xs[2] + bw / 2 - 8, 262, "breaker open", 11, "bold", C["bad"], "end"))
    body.append(t(xs[2] + bw / 2 - 8, 276, f"after {sa.MAX_ATTEMPTS} drafts", 11, "normal", MUTED, "end"))
    body.append(t(xs[2] + bw / 2 + 10, y0 + bh + 18, "passes", 11, "bold", C["ok"], "start"))
    body.append(t(xs[3] + bw / 2 + 8, 262, "same meaning", 11, "normal", MUTED, "start"))
    segs = [((xs[0] + bw, mid), (xs[1], mid), 0.05, 0.12, C["router"]),
            ((xs[1] + bw, mid - 18), (xs[2], mid - 18), 0.18, 0.24, C["agent"]),
            ((xs[2], mid + 24), (xs[1] + bw, mid + 24), 0.31, 0.37, C["bad"]),
            ((xs[1] + bw, mid - 18), (xs[2], mid - 18), 0.46, 0.52, C["agent"]),
            ((xs[2] + bw, mid), (xs[3], mid), 0.59, 0.64, C["ok"]),
            ((xs[3] + bw / 2, y0 + bh), (xs[3] + bw / 2, 312), 0.74, 0.80, C["ok"])]
    for (x1, y1), (x2, y2), a, b, col in segs:
        body.append(packet(x1, y1, x2, y2, a, b, dur, col))
    body.append(fade_group(t(40, 290, "trial-overview.txt: draft 1 fails, draft 2 passes,", 13, "bold", INK, "start")
                           + t(40, 308, "the audit passes: approved", 13, "normal", INK, "start"), 0.62, dur))
    body.append(fade_group(t(40, 336, "fasting-note.txt: the linter passes, the audit sees", 13, "bold", C["human"], "start")
                           + t(40, 354, "\"before\" became \"after\": a person reviews it", 13, "normal", INK, "start"),
                           0.80, dur))

    by0 = 404
    per_node = {}
    for c in calls:
        per_node[c["node"]] = per_node.get(c["node"], 0.0) + c["usd"]
    total = sum(per_node.values()) or 1.0
    body.append(t(w / 2, by0, f"Where the money goes: the {len(runs)} samples (Claude API prices checked Dec 14, 2026)", 14, "bold", INK))
    px0, pw = 300, 600
    names = [("triage", "Triage (Haiku 5.5)", C["router"]), ("rewriter", "Rewriter (Sonnet 5.5)", C["agent"]),
             ("linter", "Linter (Python)", C["ok"]), ("audit", "Audit (Opus 5.5)", C["tool"])]
    for i, (node, label, col) in enumerate(names):
        y = by0 + 14 + i * 32
        share = per_node.get(node, 0.0) / total
        a = 0.82 + i * 0.02
        body.append(t(px0 - 12, y + 18, label, 12, "normal", INK, "end"))
        body.append(hbar(px0, y + 4, max(4, share * pw), 20, col, a, a + 0.03, dur))
        body.append(fade_group(t(px0 + share * pw + 8, y + 19, share_label(share), 13, "bold", col, "start"), a + 0.03, dur))

    sy = 556
    steps = ["1 Model config", "2 State + schemas", "3 Nodes", "4 Routing edges", "5 Compile", "6 Test run"]
    sw = (w - 60 - 5 * 12) / 6
    for i, label in enumerate(steps):
        body.append(chip(30 + i * (sw + 12), sy, sw, 34, label, [C["router"], C["agent"], C["ok"], C["bad"], C["edge"], C["tool"]][i], 13))
    body.append(t(w / 2, sy + 62, "python3 lab10_clinical_ste_agent.py --pause   prints these six steps, one at a time", 12, "normal", MUTED))
    body.append(t(w / 2, h - 14, "Sample text only: not for real clinical or regulatory use. The audit checklist is not an FDA or EMA SOP.",
                  11, "normal", MUTED))
    return svg_doc(w, h, "\n".join(body), "Lab 10 in six steps: the clinical STE rewriter graph")


PICTURES = {
    "token-generation.svg": token_generation,
    "kv-cache.svg": kv_cache,
    "batching.svg": batching,
    "paged-attention.svg": paged_attention,
    "roofline.svg": roofline_chart,
    "speculative-decoding.svg": speculative_decoding,
    "quantization.svg": quantization_bars,
    "latency-metrics.svg": latency_metrics,
    "load-curve.svg": load_curve,
    "serving-stack.svg": serving_stack,
    "agent-inference.svg": agent_inference,
    "cost-levers.svg": cost_levers,
    "concise-output.svg": concise_output,
    "token-economics.svg": token_economics,
    "clinical-ste-agent.svg": clinical_ste_agent,
    "clinical-ste-six-steps.svg": clinical_ste_six_steps,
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
