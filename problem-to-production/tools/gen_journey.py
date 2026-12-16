#!/usr/bin/env python3
"""
Draw the visual journey pictures (problem-to-production/visual-journey/images/).

One picture per phase, in the style of the banking agent workshop deck: each phase shows the complete
picture as of that phase, with a NEW badge on what the phase adds. Extra pictures cover the whole
journey, the Docker image flow, choosing a cloud and the cloud service map.

Pillow is needed to redraw the pictures (pip install pillow). Learners don't need it: the PNG files are
committed. Run from the repository root:

    python3 problem-to-production/tools/gen_journey.py            # redraw all
    python3 problem-to-production/tools/gen_journey.py --out DIR  # draw into another folder (tests)

The cloud service table is also written into visual-journey/cloud-guide.md between its markers, so the
picture and the text can't drift apart.
"""

from __future__ import annotations

import argparse
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.dirname(HERE)
OUT_DIR = os.path.join(MODULE, "visual-journey", "images")
CLOUD_GUIDE = os.path.join(MODULE, "visual-journey", "cloud-guide.md")
sys.path.insert(0, HERE)

from journey_draw import INK, KINDS, MUTED, RED, TEAL, Picture, font, s, wrap  # noqa: E402

GREEN_INK = (40, 120, 60)


# ---------------------------------------------------------------------------------------------------
# The whole journey on one page
# ---------------------------------------------------------------------------------------------------

PHASES = [
    ("1", "Requirements", "What problem, for whom, and how will we know it works?",
     "Problem statement, EARS requirements, NFRs with numbers, never list", "Lab 1: requirements linter",
     "Product owner, users, risk"),
    ("2", "Planning", "Can we afford it, which model runs where, and who owns what?",
     "Business case in tokens, model strategy ADR, plan, risk register, eval plan", "Lab 2: tokenomics",
     "Product, architect, finance"),
    ("3", "Design", "What will we build, and how does it fail safely?",
     "Architecture, ADRs, threat model, capacity model, draft SLOs", "Lab 3: capacity for millions",
     "Architect, security, SRE"),
    ("4", "Sandbox", "Can every engineer run the whole system on a laptop?",
     "Docker compose stack, model image, smoke test, secrets kept out of Git", "Lab 4: smoke test, vLLM in Docker",
     "Engineers, platform"),
    ("5", "Development", "Are we building thin slices, each one tested?",
     "Agent with tool gateway, PII routing, guardrails, evals in CI, traces", "Lab 5: zero trust and PII routing",
     "Engineers, evals owner, security"),
    ("6", "Preprod", "Does it hold under real load and real attacks?",
     "Load test report, the knee, red-team findings, tuned serving settings", "Lab 6: load test and the knee",
     "SRE, red team, engineers"),
    ("7", "Readiness", "Is it ready for millions of users and for a bad day?",
     "SLOs, burn-rate alerts, runbooks, failover drill, go or no-go", "Lab 7: burn rates and failover",
     "SRE, on-call, risk, product"),
    ("8", "Go-live", "Can we release, watch, roll back and improve?",
     "Rollout plan, canary 1% to 100%, hypercare, postmortems, new evals", "Lab 8: canary decisions",
     "Release manager, SRE, support"),
]

ENVS = [(1, 3, "On paper and the whiteboard", "doc"), (4, 4, "Laptop", "green"),
        (5, 5, "CI and dev cluster", "blue"), (6, 6, "Preprod", "llm"), (7, 8, "Production", "gate")]


def journey_map() -> Picture:
    p = Picture(1600, 1010, "From problem to production: the whole journey",
                "Eight phases, one agent. Each arrow is an exit gate: you move on only with evidence.")
    col_w, gap, x0 = 162, 14, 196

    def cx(i):
        return x0 + (i - 1) * (col_w + gap)

    for first, last, label, kind in ENVS:
        x = cx(first)
        w = cx(last) + col_w - x
        p.box(f"env{first}", x, 140, w, 44, label, kind=kind, size=14)
    rows = [(200, 86, "Phase"), (306, 118, "The question"), (444, 150, "You produce"), (614, 78, "Hands-on"),
            (712, 78, "Who is in the room")]
    for y, h, label in rows:
        p.text(40, y + h / 2 - 10, label, size=15, weight="bold")
    p.text(40, 150, "Where it runs", size=15, weight="bold")
    for i, (num, name, question, produce, lab, who) in enumerate(PHASES, start=1):
        x = cx(i)
        p.box(f"ph{i}", x, 200, col_w, 86, f"{num}. {name}", kind="green", size=18, weight="bold")
        p.box(f"q{i}", x, 306, col_w, 118, question, kind="white", size=14, weight="regular")
        p.box(f"d{i}", x, 444, col_w, 150, produce, kind="doc", size=14, weight="regular")
        p.box(f"l{i}", x, 614, col_w, 78, lab, kind="grey", size=13, weight="regular")
        p.box(f"w{i}", x, 712, col_w, 78, who, kind="user", size=13, weight="regular")
        if i > 1:
            p.arrow(f"ph{i - 1}", "r", f"ph{i}", "l")
    mid = col_w / 2
    p.arrow("w8", "b30", "w5", "b", "Incidents become new eval cases (back to phase 5)",
            via=[(cx(8) + col_w * 0.3, 838), (cx(5) + mid, 838)], color=RED)
    p.arrow("w8", "b70", "w1", "b", "New needs start a new phase 1", dashed=True,
            via=[(cx(8) + col_w * 0.7, 884), (cx(1) + mid, 884)], color=RED, label_at=0.35)
    p.show_legend = False
    p.used_kinds.discard("white")
    return p


# ---------------------------------------------------------------------------------------------------
# Phase 1: requirements
# ---------------------------------------------------------------------------------------------------

def phase1() -> Picture:
    p = Picture(1600, 1000, "Phase 1: Problem and requirements",
                "What problem are we solving, for whom, and how will we know it works? "
                "No code yet: the output is words that a test can pass or fail.", phase=1)
    p.group("who", 40, 150, 320, 560, "Who has the problem", color=MUTED, dashed=False)
    p.box("cust", 60, 180, 280, 70, "5 million retail customers\nwant answers at 2 a.m.", kind="user")
    p.box("staff", 60, 270, 280, 70, "600 contact-centre staff\nanswer the same 10 questions", kind="user")
    p.box("owner", 60, 360, 280, 70, "Business owner\npays $4.00 per contact today", kind="user")
    p.box("risk", 60, 450, 280, 70, "Risk and compliance\nown the never list", kind="user")
    p.box("data", 60, 540, 280, 140, "Today's numbers\n1.2 million chats and calls a month; top 10 reasons; "
          "average handling time", kind="grey")

    p.box("ps", 440, 230, 260, 100, "Problem statement\none page, with today's numbers", kind="doc")
    p.box("uj", 440, 420, 260, 100, "User journeys\nthe top tasks, step by step", kind="doc")
    p.arrow("who", "r", "ps", "l", "interviews\nand data")
    p.arrow("ps", "b", "uj", "t")

    p.box("fr", 790, 150, 380, 130, "Functional requirements in EARS\n\"When the customer asks for the "
          "balance, the agent shall show the balance of the signed-in customer's own account.\"", kind="doc")
    p.box("nfr", 790, 310, 380, 170, "Non-functional requirements\nEach has a number and a unit.\n"
          "NFR-01 first token p95 under 1.5 s\nNFR-02 99.9% of turns without error\n"
          "NFR-03 peak 104 turns a second", kind="doc")
    p.box("never", 790, 510, 380, 130, "Never list\nNever move money without step-up. Never invent a policy. "
          "Never show another customer's data.", kind="gate")
    for k in ("fr", "nfr", "never"):
        p.arrow("uj", "r", k, "l")

    p.box("evals", 1260, 300, 300, 130, "Acceptance evals\nEvery requirement becomes a test case "
          "before anyone writes code", kind="green")
    for k in ("fr", "nfr", "never"):
        p.arrow(k, "r", "evals", "l")
    p.box("lint", 1260, 500, 300, 90, "Lab 1: requirements linter\nflags vague words like \"fast\"",
          kind="green")
    p.arrow("lint", "t", "evals", "b", dashed=True)

    p.box("story", 440, 690, 730, 90, "Real incident: Air Canada's chatbot invented a refund policy\n"
          "A never-list line plus a grounded-answer eval would have caught it before customers did.",
          kind="white", size=15)
    p.gate(820, "Exit gate: every requirement is testable and has an owner; NFRs have numbers; "
                "risk and compliance have signed the never list")
    return p


# ---------------------------------------------------------------------------------------------------
# Phase 2: planning
# ---------------------------------------------------------------------------------------------------

def phase2() -> Picture:
    p = Picture(1600, 1000, "Phase 2: Planning",
                "Can we afford it, which model runs where, and who owns each gate? "
                "Tokens are the new unit of cost, so the business case is written in tokens.", phase=2)
    p.group("tok", 40, 150, 470, 640, "Tokenomics (lab 2)")
    p.box("turns", 70, 190, 410, 70, "45 million turns a month\nfrom 1.2 million contacts and growth",
          kind="white")
    p.box("tpt", 70, 300, 410, 80, "x tokens per turn\ninput (system prompt, history, tool results) "
          "and output", kind="white")
    p.box("price", 70, 420, 410, 70, "x price per million tokens\nchecked on the provider's page",
          kind="white")
    p.box("cpc", 70, 530, 410, 70, "= about $0.014 per conversation\nwith prompt caching on", kind="green")
    p.box("value", 70, 640, 410, 110, "Business case\nContacts the agent closes x $4.00, minus model "
          "and running costs: about $8.7 million a month net", kind="doc")
    for a, b in (("turns", "tpt"), ("tpt", "price"), ("price", "cpc"), ("cpc", "value")):
        p.arrow(a, "b", b, "t")

    p.group("model", 560, 150, 560, 640, "Model strategy")
    p.box("q", 700, 190, 280, 60, "Which model runs where?", kind="white", weight="bold")
    p.box("a", 580, 300, 165, 190, "A. Enterprise API only\nClaude through a gateway. Best quality; "
          "card data would leave the bank", kind="llm", size=15)
    p.box("b", 758, 300, 165, 190, "B. Self-hosted only\nOpen-weight model on vLLM. 57 GPU replicas; "
          "lower eval scores", kind="llm", size=15)
    p.box("c", 936, 300, 165, 190, "C. Hybrid\nCard-data turns on a self-hosted model, the rest on Claude. "
          "3 GPU replicas", kind="llm", size=15, thick=True, badge=("CHOSEN", GREEN_INK))
    for k in ("a", "b", "c"):
        p.arrow("q", "b", k, "t")
    p.box("adr", 700, 560, 280, 70, "ADR-001: hybrid model strategy", kind="doc")
    p.arrow("c", "b", "adr", "r", via=[(1018, 595)])
    p.text(590, 670, "Self-hosting pays only above about 2,250 million output tokens a month. "
           "Brightly Bank's card-data traffic is far below that, so the GPU tier is there for data "
           "residency, not to save money.", size=15, width=510)

    p.group("plan", 1170, 150, 390, 640, "Plan")
    items = [("m", "Milestones = the 8 phase gates\neach with a named owner"),
             ("ws", "Walking skeleton first\none thin slice through every layer"),
             ("raci", "RACI\nwho decides, who does, who signs"),
             ("rr", "Risk register\nR-05: model provider outage at peak"),
             ("ep", "Eval plan\ngolden set, judges, pass marks")]
    for i, (k, t) in enumerate(items):
        p.box(k, 1195, 185 + i * 118, 340, 92, t, kind="doc")
    p.gate(830, "Exit gate: cost per conversation and break-even computed; model strategy decided in an "
                "ADR; every gate has an owner; the eval plan exists before the code")
    return p


# ---------------------------------------------------------------------------------------------------
# Phase 3: design (the full target architecture)
# ---------------------------------------------------------------------------------------------------

def phase3(new: bool = False, title: str | None = None) -> Picture:
    p = Picture(1600, 1260, title or "Phase 3: Design",
                "What will we build, and how does it fail safely? The model proposes; the gateways "
                "decide. Every box here traces back to a requirement or a threat.", phase=3)
    p.box("docs", 40, 150, 560, 110, "You also produce\nADRs, a threat model against the OWASP lists for "
          "LLM and agentic apps, a capacity model (104 turns a second to 3 zone-safe GPU replicas) and "
          "draft SLOs", kind="doc", size=15)
    p.box("ui", 700, 150, 200, 70, "Chat UI\n(web and mobile app)", kind="user")
    p.box("edge", 640, 260, 320, 70, "Edge layer\nWAF, DDoS protection, rate limits", kind="blue")
    p.box("idp", 1110, 260, 300, 70, "Bank's identity provider\ncustomer sign-in with MFA", kind="blue")
    p.box("api", 640, 370, 320, 70, "API gateway\nchecks the customer's token", kind="blue")
    p.arrow("ui", "b", "edge", "t")
    p.arrow("edge", "b", "api", "t")
    p.arrow("edge", "r", "idp", "l", "sign in")

    p.group("agents", 360, 480, 880, 300, "Agent layer")
    p.box("coord", 690, 505, 220, 70, "Coordinator agent", kind="green")
    p.box("acc", 410, 660, 220, 70, "Accounts agent", kind="green")
    p.box("txn", 690, 660, 220, 70, "Transactions agent", kind="green")
    p.box("svc", 970, 660, 220, 70, "Service agent", kind="green")
    p.arrow("api", "b", "coord", "t")
    for k in ("acc", "txn", "svc"):
        p.arrow("coord", "b", k, "t")

    p.box("screen", 40, 490, 270, 70, "Input screen\nprompt-injection check", kind="blue")
    p.box("pii", 40, 590, 270, 70, "PII redaction\nbefore any third-party call", kind="blue")
    p.cylinder("sess", 40, 690, 270, 100, "Session store\nhistory and shared state", kind="blue")
    p.arrow("agents", "l30", "screen", "r")
    p.arrow("agents", "l52", "pii", "r")
    p.arrow("agents", "l85", "sess", "r")

    p.box("router", 1290, 490, 270, 70, "Model router\npicks a model per turn", kind="blue")
    p.box("self", 1290, 600, 270, 90, "Self-hosted open-weight model\nvLLM, in-country: card-data turns",
          kind="llm")
    p.box("claude", 1290, 720, 270, 90, "Enterprise API\nClaude through the LLM gateway", kind="llm")
    p.arrow("agents", "r30", "router", "l")
    p.arrow("router", "b", "self", "t")
    p.arrow("router", "r", "claude", "r", via=[(1585, 525), (1585, 765)])

    p.box("tgw", 560, 830, 480, 80, "Tool gateway: the authorization check\ndefault deny, scopes from the "
          "token, limits, step-up, approval", kind="blue", thick=True)
    p.box("appr", 1110, 830, 300, 80, "Human approval queue\nfor large amounts", kind="blue")
    for k in ("acc", "txn", "svc"):
        p.arrow(k, "b", "tgw", "t")
    p.arrow("tgw", "r", "appr", "l")

    p.box("mcp1", 420, 990, 210, 60, "Accounts MCP server", kind="green", size=14)
    p.box("mcp2", 695, 990, 210, 60, "Transactions MCP server", kind="green", size=14)
    p.box("mcp3", 970, 990, 210, 60, "Service MCP server", kind="green", size=14)
    for k in ("mcp1", "mcp2", "mcp3"):
        p.arrow("tgw", "b", k, "t")
    p.box("core", 400, 1090, 800, 60, "Core banking systems\naccounts, payments, cards, CRM", kind="grey")
    for k in ("mcp1", "mcp2", "mcp3"):
        p.arrow(k, "b", "core", "t")

    p.box("obs", 40, 840, 270, 80, "Observability\ntraces, tokens, cost per turn", kind="blue")
    p.box("cost", 40, 950, 270, 70, "Cost tracker\nbudget per turn, loop cap", kind="green")
    p.arrow("agents", "b10", "obs", "r", via=[(448, 880)])
    p.gate(1170, "Exit gate: architecture and ADRs reviewed; every OWASP risk has a control or an owner; "
                 "capacity model from customers to replicas; SLOs drafted", h=56)
    return p


# ---------------------------------------------------------------------------------------------------
# Phase 4: sandbox
# ---------------------------------------------------------------------------------------------------

def phase4() -> Picture:
    p = Picture(1600, 1000, "Phase 4: Sandbox setup",
                "Can every engineer run the whole system on a laptop, safely? Same API as production, "
                "no real data, failures on demand.", phase=4)
    p.group("laptop", 40, 160, 1110, 550, "Your laptop: docker compose up (one private network)")
    p.box("dev", 70, 200, 220, 80, "You\nIDE, terminal, git", kind="user")
    p.box("agent", 390, 200, 290, 90, "Agent app container\nyour code, the same image CI builds",
          kind="green", new=True)
    p.box("mock", 790, 200, 330, 110, "mock-llm container\nsame API as vLLM; injects latency, errors, "
          "429s and queueing", kind="llm", new=True)
    p.box("vllm", 790, 360, 330, 110, "vllm-cpu container\na tiny open-weight model baked into an image "
          "(compose profile vllm-cpu)", kind="llm", new=True)
    p.box("tools", 390, 360, 290, 90, "Fake tools and core systems\nsynthetic customers only", kind="grey",
          new=True)
    p.box("env", 70, 360, 220, 90, "Secrets in .env\ngit-ignored; never in code", kind="blue", new=True)
    p.box("smoke", 390, 520, 290, 90, "Smoke test\n4 checks through the same calls production makes",
          kind="green", new=True)
    p.box("trace", 790, 520, 330, 90, "Local traces\nmodel, tokens and latency for every turn", kind="blue",
          new=True)
    p.text(70, 650, "Have a GPU? The vllm-gpu and ollama profiles run bigger models with the same calls. "
           "Images are pinned to a version, never \"latest\".", size=15, width=1050)
    p.arrow("dev", "r", "agent", "l")
    p.arrow("agent", "r30", "mock", "l30")
    p.arrow("agent", "r60", "vllm", "l", via=[(735, 254), (735, 415)])
    p.arrow("agent", "b", "tools", "t")
    p.arrow("env", "r", "agent", "l75", dashed=True)
    p.arrow("smoke", "t", "tools", "b", dashed=True)
    p.arrow("agent", "r85", "trace", "l", via=[(760, 276), (760, 565)], dashed=True)

    p.text(1200, 165, "Never in the sandbox", size=17, weight="bold", color=RED)
    for i, t in enumerate(["Real customer data", "Production credentials or keys",
                           "Unpinned images (the latest tag)", "Paid API calls without a spend cap"]):
        p.box(f"no{i}", 1200, 205 + i * 95, 360, 70, t, kind="gate", size=15)
    p.box("labbox", 1200, 590, 360, 120, "Lab 4\nbuild the model image, start it, send the same request "
          "you'd send in production, and watch a 429 get retried", kind="green", size=15)
    p.gate(750, "Exit gate: docker compose up works from a clean clone; the smoke test passes 4 of 4; no "
                "secret in Git; every image pinned")
    return p


# ---------------------------------------------------------------------------------------------------
# Phase 5: development
# ---------------------------------------------------------------------------------------------------

def phase5() -> Picture:
    p = Picture(1600, 1060, "Phase 5: Development",
                "Are we building in thin slices, with every change tested? This is harness engineering: "
                "the code around the model decides what it may do.", phase=5)
    p.group("harness", 40, 160, 1010, 420, "The agent you build: the harness around the model")
    p.box("coord", 75, 200, 290, 80, "Coordinator and sub-agents\nfrom the design", kind="green")
    p.box("screen", 75, 320, 290, 80, "Input screen\nflags injection attempts", kind="blue", new=True)
    p.box("pii", 75, 440, 290, 100, "PII router\nturns with card data go to the self-hosted model",
          kind="blue", new=True)
    p.box("retry", 410, 200, 290, 80, "Retries, timeouts, budgets\ncapped; no endless loops", kind="green",
          new=True)
    p.box("tgw", 410, 320, 290, 80, "Tool gateway\ndefault deny; identity from the token", kind="blue",
          new=True, thick=True)
    p.box("step", 410, 440, 290, 100, "Step-up and approval\none-time code; a colleague approves "
          "large amounts", kind="blue", new=True)
    p.box("trace", 745, 200, 280, 80, "Traces\nmodel, tokens, cost, gateway decision", kind="blue",
          new=True)
    p.box("evals", 745, 320, 280, 80, "Eval suite\ngolden set, guardrail cases, judge", kind="green",
          new=True)
    p.box("prompts", 745, 440, 280, 100, "Prompts and tool specs in Git\nwritten in Simplified Technical "
          "English (STE-100)", kind="doc", new=True)

    p.group("loop", 1100, 160, 460, 420, "Your inner loop")
    p.box("slice", 1135, 200, 390, 70, "Pick one thin slice\none user journey, end to end", kind="white")
    p.box("code", 1135, 300, 390, 70, "Build it and run it in the sandbox", kind="white")
    p.box("local", 1135, 400, 390, 70, "Evals pass on your machine", kind="white")
    p.box("pr", 1135, 500, 390, 60, "Open a pull request", kind="white", weight="bold")
    for a, b in (("slice", "code"), ("code", "local"), ("local", "pr")):
        p.arrow(a, "b", b, "t")

    p.group("ci", 40, 640, 1520, 200, "Every pull request: the CI pipeline (a failed step blocks the merge)")
    steps = [("c1", "Unit tests", "green"), ("c2", "Guardrail tests\ninjection, PII, never list", "gate"),
             ("c3", "Eval suite\nscores against the pass marks", "green"),
             ("c4", "Security scans\ncode, dependencies, secrets", "blue"),
             ("c5", "Build image\nmulti-stage, non-root", "blue"),
             ("c6", "Scan, SBOM, sign\nTrivy, Syft, cosign", "blue"),
             ("c7", "Push to registry\nby digest, for preprod", "blue")]
    for i, (k, t, kind) in enumerate(steps):
        p.box(k, 65 + i * 212, 690, 190, 110, t, kind=kind, size=15, new=True)
        if i:
            p.arrow(steps[i - 1][0], "r", k, "l")
    p.arrow("pr", "b", "ci", "t95", via=[(1330, 610), (1484, 610)])
    p.gate(880, "Exit gate: every tool behind the gateway with default deny; PII routing tested; evals and "
                "guardrail tests run on every change; a trace for every turn")
    return p


# ---------------------------------------------------------------------------------------------------
# Phase 6: preprod
# ---------------------------------------------------------------------------------------------------

def phase6() -> Picture:
    p = Picture(1600, 1000, "Phase 6: Preprod",
                "Does it hold under real load and real attacks? Same images by digest, same config, "
                "masked data. Find the breaking point before customers do.", phase=6)
    p.group("pre", 370, 160, 800, 520, "Preprod cluster: production's twin, smaller")
    p.box("edge", 410, 200, 320, 70, "Edge and API gateway", kind="blue")
    p.box("pods", 410, 320, 320, 90, "Agent pods\n3 replicas, autoscaling on", kind="green")
    p.box("core", 410, 460, 320, 90, "Core systems\nmasked or synthetic data", kind="grey")
    p.box("dash", 810, 200, 330, 70, "Dashboards\np50, p95, p99, goodput, errors", kind="blue", new=True)
    p.box("gpu", 810, 320, 330, 90, "vLLM on a GPU node\nthe real open-weight model", kind="llm", new=True)
    p.box("api", 810, 460, 330, 90, "Enterprise API\npreprod quota and keys", kind="llm")
    p.arrow("edge", "b", "pods", "t")
    p.arrow("pods", "b", "core", "t", "tool\ngateway")
    p.arrow("pods", "r", "gpu", "l")
    p.arrow("pods", "r80", "api", "l")
    p.arrow("gpu", "t", "dash", "b", dashed=True)

    p.box("load", 40, 190, 290, 100, "Step load test\nk6 or Locust at 0.5x, 1x, 2x and 3x the peak",
          kind="green", new=True)
    p.box("red", 40, 320, 290, 90, "Red team\ninjection, jailbreaks, data theft", kind="gate", new=True)
    p.box("chaos", 40, 440, 290, 100, "Failure drills\nprovider outage, 429s, a slow tool, a lost pod",
          kind="gate", new=True)
    p.box("evs", 40, 570, 290, 90, "Evals at scale\nthousands of cases, the judge, drift", kind="green",
          new=True)
    p.arrow("load", "r", "edge", "l")
    p.arrow("red", "r", "pre", "l45")
    p.arrow("chaos", "r", "pre", "l66")
    p.arrow("evs", "r", "pre", "l88")

    def knee(d, _s):
        x0, y0, w, h = 1240, 230, 300, 210
        d.line([(s(x0), s(y0 + h)), (s(x0 + w), s(y0 + h))], fill=INK, width=s(2))
        d.line([(s(x0), s(y0)), (s(x0), s(y0 + h))], fill=INK, width=s(2))
        good = [(0, 0.05), (0.2, 0.3), (0.4, 0.55), (0.55, 0.72), (0.65, 0.8), (0.75, 0.78), (0.85, 0.6),
                (1.0, 0.35)]
        p95 = [(0, 0.12), (0.2, 0.13), (0.4, 0.16), (0.55, 0.2), (0.65, 0.3), (0.75, 0.55), (0.85, 0.82),
               (1.0, 0.97)]
        for pts, color in ((good, (63, 143, 85)), (p95, RED)):
            d.line([(s(x0 + a * w), s(y0 + h - b * h)) for a, b in pts], fill=color, width=s(3))
        kx = x0 + 0.65 * w
        d.line([(s(kx), s(y0)), (s(kx), s(y0 + h))], fill=MUTED, width=s(1))
        d.text((s(kx + 6), s(y0)), "the knee", font=font(13, "bold"), fill=INK)
        d.text((s(x0 + 8), s(y0 + h + 8)), "load (turns a second)", font=font(12), fill=MUTED)
        d.text((s(x0 + 10), s(y0 + 30)), "goodput", font=font(13, "bold"), fill=(63, 143, 85))
        d.text((s(x0 + 150), s(y0 + h - 40)), "p95 latency", font=font(13, "bold"), fill=RED)

    p.box("kneebox", 1210, 160, 350, 330, "", kind="white")
    p.text(1230, 180, "Lab 6: load test and the knee", size=16, weight="bold")
    p.custom(knee)
    p.box("knobs", 1210, 520, 350, 160, "Tuning knobs\nbatch size, max tokens, KV cache memory, "
          "quantisation, prompt caching, replicas", kind="doc", new=True)
    p.text(370, 700, "Plan capacity from the last load step that stays inside the SLO, not from the "
           "highest number the test reached.", size=15, width=800)
    p.gate(820, "Exit gate: SLOs met at 2x the forecast peak; every red-team finding fixed or accepted by "
                "risk; failure drills show the fallback working")
    return p


# ---------------------------------------------------------------------------------------------------
# Phase 7: production readiness for millions of users
# ---------------------------------------------------------------------------------------------------

def phase7() -> Picture:
    p = Picture(1600, 1100, "Phase 7: Production readiness for millions of users",
                "Is it ready for 5 million customers, and for a bad day? Spread over zones, test the "
                "failover, alert on the error budget, write the runbooks.", phase=7)
    p.box("users", 690, 150, 220, 60, "5 million customers", kind="user")
    p.box("front", 590, 240, 420, 70, "Global DNS and front door\nWAF, health checks, failover",
          kind="blue", new=True)
    p.arrow("users", "b", "front", "t")

    p.group("ra", 40, 350, 900, 420, "Primary region: 3 availability zones")
    p.box("api", 75, 390, 250, 80, "API gateway\nquotas per customer", kind="blue")
    p.box("pods", 370, 390, 260, 80, "Agent pods\nautoscale on queue depth", kind="green", new=True)
    p.box("gpu", 675, 390, 240, 90, "GPU node pool\nvLLM, 3 replicas over 3 zones", kind="llm", new=True)
    p.cylinder("sess", 75, 510, 250, 110, "Session store\nreplicated across zones", kind="blue")
    p.box("cache", 370, 510, 260, 80, "Caches\nprompt cache, answer cache", kind="blue", new=True)
    p.box("tgw", 675, 510, 240, 80, "Tool gateway\nto core systems", kind="blue")
    p.box("hard", 75, 650, 840, 90, "Hardening\npod disruption budgets, network policies, non-root, read-only root "
          "file system, resource limits", kind="blue", new=True)
    p.arrow("front", "b", "api", "t", via=[(800, 330), (200, 330)])
    p.arrow("api", "r", "pods", "l")
    p.arrow("pods", "r", "gpu", "l")

    p.group("rb", 980, 350, 580, 200, "Second region: warm standby")
    p.box("rbs", 1010, 390, 520, 120, "Same stack, scaled down\nsame images by digest; data replicated; "
          "failover drilled every quarter", kind="green", new=True)
    p.arrow("front", "r", "rb", "t", "failover", dashed=True)
    p.box("api2", 980, 590, 580, 100, "Enterprise API\nquota raised to about 67 million tokens a minute; "
          "a fallback model for an outage", kind="llm", new=True)
    p.arrow("ra", "r70", "api2", "l")

    ops = [("slo", "SLO dashboards\n99.9% of turns; p95 targets", "blue"),
           ("burn", "Burn-rate alerts\nfast burn pages, slow burn tickets", "blue"),
           ("run", "Runbooks in STE\nfirst check, first action", "doc"),
           ("costa", "Cost alerts\n150% of the hourly budget", "green"),
           ("go", "Go or no-go review\nevery line with evidence", "gate")]
    for i, (k, t, kind) in enumerate(ops):
        p.box(k, 40 + i * 306, 820, 280, 90, t, kind=kind, new=True, size=15)
        if i:
            p.arrow(ops[i - 1][0], "r", k, "l")
    p.gate(950, "Exit gate: failover drill passed; burn-rate alerts and on-call tested; load test at 2x peak "
                "done; runbooks reviewed; one open blocker means no-go")
    return p


# ---------------------------------------------------------------------------------------------------
# Phase 8: production implementation
# ---------------------------------------------------------------------------------------------------

def phase8() -> Picture:
    p = Picture(1600, 1000, "Phase 8: Production implementation (go-live)",
                "Can we release safely, watch it and keep improving? Small steps, written rules, "
                "automatic rollback. Then the work becomes a habit.", phase=8)
    p.box("rc", 40, 190, 250, 100, "Release candidate\nimage@sha256, signed, the one preprod tested",
          kind="doc", new=True)
    p.box("eg", 330, 190, 190, 100, "Offline eval gate\nall suites pass", kind="gate", new=True)
    p.arrow("rc", "r", "eg", "l")
    steps = ["1%", "5%", "25%", "50%", "100%"]
    for i, t in enumerate(steps):
        p.box(f"c{i}", 570 + i * 200, 190, 150, 100, f"{t}\nof customers", kind="green", new=True, size=22,
              weight="bold")
    p.arrow("eg", "r", "c0", "l", "pass")
    for i in range(1, len(steps)):
        p.arrow(f"c{i - 1}", "r", f"c{i}", "l", "gates\nok")
    p.text(570, 485, "At every step the gates compare the new version with the current one: errors, p95 "
           "latency, cost per task and live eval scores, with a minimum number of requests.", size=14,
           width=750)
    p.box("rb", 570, 400, 750, 70, "Automatic rollback to the previous digest\nwhen any gate fails",
          kind="gate", thick=True, new=True)
    for i in range(4):
        p.arrow(f"c{i}", "b", "rb", f"t{10 + i * 22}", dashed=True, color=RED)
    p.box("gitops", 40, 400, 480, 70, "GitOps\nArgo CD applies the manifest from Git; nobody runs kubectl "
          "by hand", kind="blue", new=True)
    p.box("flags", 40, 500, 480, 70, "Feature flags and kill switches\nturn off one tool without a release",
          kind="blue", new=True)

    loop = [("hc", "Hypercare\n2 weeks of extra watch", "blue"),
            ("inc", "Incident\nfound by an alert or a customer", "gate"),
            ("pm", "Blameless postmortem\nwritten in STE", "doc"),
            ("nev", "New eval cases\nthe failure can't come back", "green"),
            ("back", "Back to phase 5\nnew needs go to phase 1", "white")]
    p.group("imp", 40, 620, 1520, 170, "Business as usual: the improvement loop")
    for i, (k, t, kind) in enumerate(loop):
        p.box(k, 70 + i * 300, 665, 260, 90, t, kind=kind, new=True, size=15)
        if i:
            p.arrow(loop[i - 1][0], "r", k, "l")
    p.arrow("c4", "b", "imp", "t92", via=[(1445, 590), (1438, 590)])
    p.gate(830, "Exit gate: the release reached 100% through automatic gates, or rolled back by rule; "
                "hypercare finished; postmortems feed the eval suite")
    return p


# ---------------------------------------------------------------------------------------------------
# Docker images: build once, promote by digest
# ---------------------------------------------------------------------------------------------------

def docker_flow() -> Picture:
    p = Picture(1600, 1160, "Docker images: from source to production",
                "Two images ship the agent: your code and the model server. Build each once, scan it, "
                "sign it, and promote the same digest through every environment.")
    lane_a = [("a1", "Source in Git\napp code, prompts, tool specs", "white"),
              ("a2", "Dockerfile\nmulti-stage, base pinned by digest, non-root user", "doc"),
              ("a3", "CI build\nthe only place images are built", "blue"),
              ("a4", "Test in the container\nunit tests and evals", "green"),
              ("a5", "Scan and SBOM\nTrivy for CVEs, Syft for the bill of materials", "gate"),
              ("a6", "Sign\ncosign with the CI identity", "blue"),
              ("a7", "Push\nimage@sha256 to the private registry", "blue")]
    lane_b = [("b1", "Choose the model\nlicence allows it; passes our evals", "white"),
              ("b2", "Pin and mirror\nexact revision, weights copied to our storage", "doc"),
              ("b3", "Scan the weights\nsafetensors only; no pickle files", "gate"),
              ("b4", "Build on vLLM\nserving engine pinned (v0.35.0 in the labs)", "llm"),
              ("b5", "Evaluate this build\nsame quantisation, same settings", "green"),
              ("b6", "Sign\ncosign with the CI identity", "blue"),
              ("b7", "Push\nimage@sha256 to the private registry", "blue")]
    for key, (label, lane, y) in {"la": ("App image: your agent code", lane_a, 150),
                                  "lb": ("Model-serving image: the open-weight model", lane_b, 360)}.items():
        p.group(key, 40, y, 1520, 170, label)
        for i, (k, t, kind) in enumerate(lane):
            p.box(k, 62 + i * 212, y + 35, 192, 110, t, kind=kind, size=14)
            if i:
                p.arrow(lane[i - 1][0], "r", k, "l")
    p.cylinder("reg", 620, 580, 360, 120, "Private container registry\nECR, ACR, Artifact Registry or "
               "Harbor; images kept by digest", kind="blue")
    p.arrow("a7", "b", "reg", "r30", via=[(1442, 335), (1520, 335), (1520, 616)])
    p.arrow("b7", "b", "reg", "r70", via=[(1442, 664)])
    p.box("weights", 40, 570, 500, 140, "Where do the weights go?\nSmall model: bake them into the "
          "image (the lab does this). Large model: keep them in object storage, load them at start and "
          "check the checksum.", kind="doc", size=14)

    p.box("git", 620, 760, 360, 80, "GitOps repo\nmanifests pin image@sha256, never a tag", kind="blue")
    p.box("argo", 620, 880, 360, 70, "Argo CD\nsyncs each cluster from Git", kind="blue")
    p.arrow("reg", "b", "git", "t", "update the\ndigest")
    p.arrow("git", "b", "argo", "t")
    envs = [("dev", "Dev cluster", 120), ("pre", "Preprod cluster", 620), ("prod", "Production clusters", 1120)]
    for k, t, x in envs:
        p.box(k, x, 1000, 360, 70, f"{t}\nsame digest; only config changes", kind="green")
    p.arrow("argo", "b", "dev", "t")
    p.arrow("argo", "b", "pre", "t")
    p.arrow("argo", "b", "prod", "t")
    p.arrow("dev", "r", "pre", "l", "promote")
    p.arrow("pre", "r", "prod", "l", "promote")
    p.box("adm", 1080, 760, 420, 100, "Admission control\nthe cluster runs only images signed by our CI, "
          "from our registry (Kyverno or a Sigstore policy)", kind="gate", size=14)
    p.arrow("adm", "b", "prod", "t", dashed=True, color=RED)
    p.box("rt", 40, 760, 500, 190, "At run time\nnon-root user; read-only root file system with /tmp as "
          "tmpfs; network policy default deny; resource limits; GPU node selector; secrets from the "
          "secret store, never baked into the image", kind="doc", size=14)
    return p


# ---------------------------------------------------------------------------------------------------
# Choosing a cloud
# ---------------------------------------------------------------------------------------------------

def cloud_decision() -> Picture:
    p = Picture(1600, 1170, "Which cloud? Decide from the data, then from your estate",
                "Residency rules decide where regulated data and its model may run. Your identity, data and "
                "skills decide the rest. Checked on 16 December 2026: check again before you decide.")
    p.box("start", 600, 150, 400, 60, "Start: where must the data and the model run?", kind="white",
          weight="bold")
    p.box("q1", 560, 250, 480, 80, "Must regulated data stay in the country?\ncard data, health data, "
          "national ID (in Qatar, check the local data protection law and your regulator)", kind="white",
          size=15)
    p.arrow("start", "b", "q1", "t")
    p.box("yes", 40, 380, 560, 170, "Yes: you need an in-country region\nIn Qatar today: Azure Qatar Central "
          "(Doha) or Google Cloud Doha (me-central1), or your own data centre. AWS has no Qatar region; its "
          "nearest are Bahrain and the UAE.", kind="blue", size=15)
    p.box("no", 1000, 380, 560, 170, "No: choose the region for latency and law\nManaged Claude regions "
          "exist in the US, Europe and Asia-Pacific through Amazon Bedrock and Google Vertex AI, and in "
          "the US through Microsoft Foundry.", kind="blue", size=15)
    p.arrow("q1", "l", "yes", "t", "yes")
    p.arrow("q1", "r", "no", "t", "no")
    p.box("hyb", 40, 590, 560, 140, "The model must be in-country too\nAnthropic lists no Middle East region "
          "for Claude, so self-host an open-weight model in-country for that data and send only redacted "
          "turns to Claude: the bank's hybrid design.", kind="llm", size=15)
    p.arrow("yes", "b", "hyb", "t")
    p.box("q2", 560, 780, 480, 80, "Where do your identity, data and skills already live?\nbuild on what "
          "your team runs well today", kind="white", size=15)
    p.arrow("hyb", "b", "q2", "l", via=[(320, 820)])
    p.arrow("no", "b", "q2", "r", via=[(1280, 820)])
    outs = [("aws", "AWS\nAn AWS-first estate. Claude on Amazon Bedrock; EKS with GPU node groups. "
             "No Qatar region.", "green"),
            ("az", "Azure\nMicrosoft 365 and Entra ID shops. Claude on Microsoft Foundry; AKS; Qatar Central "
             "region.", "green"),
            ("gcp", "Google Cloud\nData in BigQuery, strong Kubernetes teams. Claude on Vertex AI; GKE; Doha "
             "region.", "green"),
            ("onp", "On-prem or private cloud\nAir-gapped or sovereign rules, or steady heavy GPU use. "
             "OpenShift or RKE2, Harbor, vLLM.", "grey")]
    for i, (k, t, kind) in enumerate(outs):
        p.box(k, 40 + i * 385, 910, 365, 130, t, kind=kind, size=15)
        p.arrow("q2", "b", k, "t")
    p.box("check", 40, 1065, 1520, 50, "Before you sign: check GPU types and quota in that region, the price, "
          "and whether the managed model is offered there. Use two clouds only for a reason you can name.",
          kind="gate", size=15)
    return p


# ---------------------------------------------------------------------------------------------------
# The cloud service map (also written into cloud-guide.md)
# ---------------------------------------------------------------------------------------------------

CLOUD_HEADERS = ["Building block", "AWS", "Azure", "Google Cloud", "On-prem or private"]
CLOUD_ROWS = [
    ["Region in Qatar", "None (nearest: Bahrain, UAE)", "Qatar Central (Doha)", "Doha (me-central1)",
     "Your data centre"],
    ["Edge, WAF, DDoS", "CloudFront, AWS WAF, Shield", "Front Door with WAF", "Cloud Load Balancing, Cloud Armor",
     "F5 or NGINX with a WAF"],
    ["API gateway", "Amazon API Gateway", "API Management", "Apigee or API Gateway", "Kong or NGINX"],
    ["Kubernetes", "EKS", "AKS", "GKE", "OpenShift or RKE2"],
    ["GPU serving (open-weight)", "EKS GPU node group, vLLM", "AKS GPU node pool, vLLM",
     "GKE GPU node pool, vLLM", "Your GPU servers, vLLM"],
    ["Managed Claude", "Amazon Bedrock", "Microsoft Foundry", "Vertex AI",
     "Claude API through your egress, or none"],
    ["Container registry", "ECR", "Azure Container Registry", "Artifact Registry", "Harbor"],
    ["Secrets and keys", "Secrets Manager, KMS", "Key Vault", "Secret Manager, Cloud KMS",
     "HashiCorp Vault, an HSM"],
    ["Customer identity", "Cognito or the bank's IdP", "Entra External ID or the bank's IdP",
     "Identity Platform or the bank's IdP", "Keycloak or the bank's IdP"],
    ["Workload identity", "EKS Pod Identity", "Entra Workload ID", "GKE Workload Identity", "SPIFFE and SPIRE"],
    ["Session store and cache", "ElastiCache, DynamoDB", "Azure Managed Redis, Cosmos DB",
     "Memorystore, Firestore", "Redis, PostgreSQL"],
    ["Vector search", "OpenSearch or pgvector", "Azure AI Search or pgvector", "Vertex AI Vector Search or pgvector",
     "pgvector, Qdrant or Milvus"],
    ["Observability", "CloudWatch, X-Ray", "Azure Monitor, Application Insights", "Cloud Monitoring, Cloud Trace",
     "Prometheus, Grafana, Tempo"],
    ["GitOps delivery", "Argo CD on EKS", "Argo CD or Flux on AKS", "Argo CD on GKE", "Argo CD"],
]


CLOUD_X0, CLOUD_Y0 = 40, 150
CLOUD_WIDTHS = [250, 312, 312, 312, 334]
CLOUD_ROW_H, CLOUD_HEAD_H = 62, 54
CLOUD_HEAD_KINDS = ["white", "llm", "blue", "green", "grey"]


def _cell(d, x, y, w, h, text, style):
    """One table cell: style is (fill, border, border width, font size, weight, vertically centred)."""
    fill, border, line, size, weight, centred = style
    d.rectangle([s(x), s(y), s(x + w), s(y + h)], fill=fill, outline=border, width=s(line))
    f = font(size, weight)
    lines = wrap(text, f, s(w - 24))
    lh = f.size * 1.25
    ty = s(y + h / 2) - lh * len(lines) / 2 if centred else s(y + 16)
    for ln in lines:
        d.text((s(x + 12), ty), ln, font=f, fill=INK)
        ty += lh


def _cloud_table(d, _s):
    xs = [CLOUD_X0]
    for w in CLOUD_WIDTHS[:-1]:
        xs.append(xs[-1] + w)
    for j, h in enumerate(CLOUD_HEADERS):
        fill, border = KINDS[CLOUD_HEAD_KINDS[j]]
        _cell(d, xs[j], CLOUD_Y0, CLOUD_WIDTHS[j], CLOUD_HEAD_H, h, (fill, border, 1.5, 17, "bold", False))
    for i, row in enumerate(CLOUD_ROWS):
        y = CLOUD_Y0 + CLOUD_HEAD_H + i * CLOUD_ROW_H
        band = (250, 251, 253) if i % 2 else (255, 255, 255)
        for j, cell in enumerate(row):
            style = (band, (214, 217, 224), 1, 14, "bold" if j == 0 else "regular", True)
            _cell(d, xs[j], y, CLOUD_WIDTHS[j], CLOUD_ROW_H, cell, style)


def cloud_map() -> Picture:
    p = Picture(1600, 1150, "The same architecture on each cloud",
                "The design from phase 3 doesn't change. Only the product names do. Service names checked on "
                "16 December 2026.")
    p.custom(_cloud_table)
    p.text(40, CLOUD_Y0 + CLOUD_HEAD_H + len(CLOUD_ROWS) * CLOUD_ROW_H + 16, "vLLM, Argo CD, Kyverno, "
           "OpenTelemetry and pgvector run on all four, which keeps the design portable. Managed Claude "
           "availability differs by region: check before you choose.", size=14, color=MUTED, width=1520)
    return p


def cloud_table_markdown() -> str:
    out = ["| " + " | ".join(CLOUD_HEADERS) + " |", "|" + "---|" * len(CLOUD_HEADERS)]
    for row in CLOUD_ROWS:
        out.append("| **" + row[0] + "** | " + " | ".join(row[1:]) + " |")
    return "\n".join(out)


def write_cloud_table(path: str = CLOUD_GUIDE) -> bool:
    """Write the table between the markers. Returns True when the file changed."""
    start, end = "<!-- cloud-table:start -->", "<!-- cloud-table:end -->"
    with open(path, encoding="utf-8") as f:
        text = f.read()
    if start not in text or end not in text:
        raise SystemExit(f"{path}: cloud table markers missing")
    head, rest = text.split(start, 1)
    _, tail = rest.split(end, 1)
    new = f"{head}{start}\n{cloud_table_markdown()}\n{end}{tail}"
    if new != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
        return True
    return False


PICTURES = {
    "00-journey-map.png": journey_map,
    "01-requirements.png": phase1,
    "02-planning.png": phase2,
    "03-design.png": phase3,
    "04-sandbox.png": phase4,
    "05-development.png": phase5,
    "06-preprod.png": phase6,
    "07-readiness.png": phase7,
    "08-go-live.png": phase8,
    "09-docker-flow.png": docker_flow,
    "10-cloud-decision.png": cloud_decision,
    "11-cloud-map.png": cloud_map,
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    ap.add_argument("--out", default=OUT_DIR, help="folder for the PNG files")
    ap.add_argument("--only", help="draw one picture, for example 04-sandbox.png")
    args = ap.parse_args(argv)
    for name, fn in PICTURES.items():
        if args.only and name != args.only:
            continue
        fn().save(os.path.join(args.out, name))
        print(f"wrote {name}")
    if args.out == OUT_DIR and not args.only and write_cloud_table():
        print("updated the cloud table in cloud-guide.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
