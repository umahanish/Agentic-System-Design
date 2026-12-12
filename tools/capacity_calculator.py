#!/usr/bin/env python3
"""
Capacity and cost calculator for the five agentic scenarios in this repo.

Run:  python3 tools/capacity_calculator.py            (all scenarios, Markdown tables)
      python3 tools/capacity_calculator.py banking    (one scenario)
      python3 tools/capacity_calculator.py --growth   (1M, 2M and 5M requests a day, every scenario)
      python3 tools/capacity_calculator.py --growth --rpd 1000000,3000000,10000000

No third-party dependencies. Every number in the scenario "scale-1m.md" files
comes from this script, so students can change an assumption and re-run.

IMPORTANT: prices are illustrative list prices (USD per 1M tokens) for teaching.
Always check the current Anthropic pricing page before using them for a budget.
"""
import math
import sys

# --------------------------------------------------------------------------
# Model tiers used throughout the repo (illustrative prices, USD / 1M tokens)
# --------------------------------------------------------------------------
MODELS = {
    # small, fast tier: routing, classification, guardrail checks, simple FAQs
    "haiku":  {"id": "claude-haiku-5-5",  "in": 0.10, "cache_read": 0.01, "out": 0.50},
    # balanced tier: the main agent loop and tool use
    "sonnet": {"id": "claude-sonnet-5-5", "in": 2.00, "cache_read": 0.10, "out": 10.00},
    # frontier tier: rare, hard reasoning (escalations, complex cases)
    "fable":  {"id": "claude-fable-5-2",  "in": 8.00, "cache_read": 0.20, "out": 40.00},
}
# NOTE: the small-tier cache-read price is an assumption (10% of input) for teaching.

SECONDS_PER_DAY = 86_400
SESSIONS_PER_ORCHESTRATOR_POD = 50   # async I/O-bound workers, measured in load test
POD_HEADROOM = 1.5                    # keep 33% spare for node loss / deploys


def call(model, n, input_tokens, cached_tokens, output_tokens):
    """One kind of LLM call made n times per request on a route."""
    return dict(model=model, n=n, inp=input_tokens, cached=cached_tokens, out=output_tokens)


# Every request pays for routing + input guard + output guard on the small tier.
COMMON = [
    call("haiku", 1, 1_500, 1_000, 60),   # intent router + input guardrail classifier
    call("haiku", 1, 2_500, 1_000, 60),   # output guardrail / grounding check
]

SCENARIOS = {
    "healthcare": dict(
        title="Healthcare: care navigation and prior authorization",
        requests_per_day=1_000_000, peak_factor=4, p95_latency_s=15,
        peak_reason="Monday 8-10am clinic opening and patient portal rush",
        routes=[
            dict(name="semantic cache hit (FAQ, clinic hours, prep instructions)", share=0.15, calls=[]),
            dict(name="simple navigation on small tier", share=0.35,
                 calls=[call("haiku", 3, 9_000, 6_000, 400)]),
            dict(name="clinical agent loop on balanced tier", share=0.47,
                 calls=[call("sonnet", 5, 14_000, 10_000, 600)]),
            dict(name="complex prior-auth reasoning on frontier tier", share=0.03,
                 calls=[call("sonnet", 4, 14_000, 10_000, 600),
                        call("fable", 1, 40_000, 20_000, 3_000)]),
        ]),
    "banking": dict(
        title="Banking: servicing, payments and fraud operations",
        requests_per_day=1_000_000, peak_factor=6, p95_latency_s=8,
        peak_reason="Payday and month-end, 9am and 6pm spikes",
        routes=[
            dict(name="semantic cache hit (rates, branch hours, how-to)", share=0.20, calls=[]),
            dict(name="balance / transactions on small tier", share=0.40,
                 calls=[call("haiku", 2, 7_000, 5_000, 300)]),
            dict(name="servicing and payments loop on balanced tier", share=0.38,
                 calls=[call("sonnet", 3, 10_000, 7_000, 450)]),
            dict(name="fraud / AML case reasoning on frontier tier", share=0.02,
                 calls=[call("sonnet", 3, 10_000, 7_000, 450),
                        call("fable", 1, 60_000, 30_000, 4_000)]),
        ]),
    "airline": dict(
        title="Airline: disruption management and customer service",
        requests_per_day=1_000_000, peak_factor=20, p95_latency_s=10,
        peak_reason="Irregular operations (storm or ATC ground stop): mass rebooking",
        routes=[
            dict(name="semantic cache hit (baggage allowance, policies)", share=0.15, calls=[]),
            dict(name="status and check-in on small tier", share=0.45,
                 calls=[call("haiku", 2, 8_000, 6_000, 300)]),
            dict(name="rebooking / servicing loop on balanced tier", share=0.38,
                 calls=[call("sonnet", 4, 12_000, 9_000, 500)]),
            dict(name="complex itinerary repair on frontier tier", share=0.02,
                 calls=[call("sonnet", 3, 12_000, 9_000, 500),
                        call("fable", 1, 50_000, 25_000, 3_000)]),
        ]),
    "ecommerce": dict(
        title="E-commerce: shopping assistant and order operations",
        requests_per_day=1_000_000, peak_factor=25, p95_latency_s=6,
        peak_reason="Flash sale / Black Friday launch minute",
        routes=[
            dict(name="semantic cache hit (shipping, returns policy)", share=0.25, calls=[]),
            dict(name="product discovery on small tier", share=0.45,
                 calls=[call("haiku", 2, 9_000, 6_000, 400)]),
            dict(name="order support / returns loop on balanced tier", share=0.29,
                 calls=[call("sonnet", 3, 10_000, 7_000, 450)]),
            dict(name="complex dispute on frontier tier", share=0.01,
                 calls=[call("sonnet", 3, 10_000, 7_000, 450),
                        call("fable", 1, 40_000, 20_000, 2_500)]),
        ]),
    "insurance": dict(
        title="Insurance: claims (FNOL) and underwriting",
        requests_per_day=1_000_000, peak_factor=15, p95_latency_s=20,
        peak_reason="Catastrophe event (hurricane, hail): first notice of loss surge",
        routes=[
            dict(name="semantic cache hit (how to file, documents needed)", share=0.15, calls=[]),
            dict(name="claim status on small tier", share=0.35,
                 calls=[call("haiku", 2, 8_000, 5_000, 300)]),
            dict(name="FNOL intake and coverage loop on balanced tier", share=0.46,
                 calls=[call("sonnet", 5, 16_000, 11_000, 700)]),
            dict(name="complex coverage / fraud review on frontier tier", share=0.04,
                 calls=[call("sonnet", 4, 16_000, 11_000, 700),
                        call("fable", 1, 80_000, 40_000, 4_000)]),
        ]),
}


def call_cost(c):
    m = MODELS[c["model"]]
    uncached = c["inp"] - c["cached"]
    per_call = (uncached * m["in"] + c["cached"] * m["cache_read"] + c["out"] * m["out"]) / 1_000_000
    return per_call * c["n"]


def analyse(key):
    s = SCENARIOS[key]
    avg_rps = s["requests_per_day"] / SECONDS_PER_DAY
    peak_rps = avg_rps * s["peak_factor"]
    concurrency = peak_rps * s["p95_latency_s"]           # Little's law, sized on p95
    pods = math.ceil(concurrency / SESSIONS_PER_ORCHESTRATOR_POD * POD_HEADROOM)

    cost_per_req = sum(call_cost(c) for c in COMMON)
    per_model = {m: dict(calls=0.0, inp=0.0, out=0.0) for m in MODELS}
    for c in COMMON:
        per_model[c["model"]]["calls"] += c["n"]
        per_model[c["model"]]["inp"] += c["n"] * c["inp"]
        per_model[c["model"]]["out"] += c["n"] * c["out"]
    route_rows = []
    for r in s["routes"]:
        rc = sum(call_cost(c) for c in r["calls"])
        cost_per_req += r["share"] * rc
        route_rows.append((r["name"], r["share"], rc))
        for c in r["calls"]:
            per_model[c["model"]]["calls"] += r["share"] * c["n"]
            per_model[c["model"]]["inp"] += r["share"] * c["n"] * c["inp"]
            per_model[c["model"]]["out"] += r["share"] * c["n"] * c["out"]

    # what it would cost with no routing and no cache: everything on the balanced loop
    naive = sum(call_cost(c) for c in COMMON) + max(
        sum(call_cost(c) for c in r["calls"]) for r in s["routes"] if r["calls"] and
        all(cc["model"] == "sonnet" for cc in r["calls"]))

    return dict(s=s, avg_rps=avg_rps, peak_rps=peak_rps, concurrency=concurrency, pods=pods,
                cost_per_req=cost_per_req, cost_per_day=cost_per_req * s["requests_per_day"],
                naive_per_day=naive * s["requests_per_day"], per_model=per_model, routes=route_rows)


def render(key):
    a = analyse(key)
    s = a["s"]
    out = []
    out.append(f"### {s['title']}\n")
    out.append(f"Peak driver: {s['peak_reason']}\n")
    out.append("| Metric | Value |\n|---|---|")
    out.append(f"| Requests per day | {s['requests_per_day']:,} |")
    out.append(f"| Average RPS | {a['avg_rps']:.1f} |")
    out.append(f"| Peak factor | {s['peak_factor']}x |")
    out.append(f"| Peak RPS | {a['peak_rps']:.0f} |")
    out.append(f"| p95 end-to-end latency budget | {s['p95_latency_s']} s |")
    out.append(f"| Concurrent sessions at peak (Little's law) | {a['concurrency']:,.0f} |")
    out.append(f"| Orchestrator pods at peak ({SESSIONS_PER_ORCHESTRATOR_POD} sessions/pod, {POD_HEADROOM}x headroom) | {a['pods']} |")
    out.append(f"| Blended LLM cost per request | ${a['cost_per_req']:.4f} |")
    out.append(f"| LLM cost per day (routed + cached) | ${a['cost_per_day']:,.0f} |")
    out.append(f"| LLM cost per day if everything ran on the balanced loop | ${a['naive_per_day']:,.0f} |")
    out.append("")
    out.append("| Route | Share of traffic | LLM cost per request on this route |\n|---|---|---|")
    for name, share, rc in a["routes"]:
        out.append(f"| {name} | {share:.0%} | ${rc:.4f} |")
    out.append("")
    out.append("| Model tier | LLM calls/s at peak | Input tokens/min at peak | Output tokens/min at peak |\n|---|---|---|---|")
    for m, v in a["per_model"].items():
        if v["calls"] == 0:
            continue
        cps = v["calls"] * a["peak_rps"]
        itpm = v["inp"] * a["peak_rps"] * 60
        otpm = v["out"] * a["peak_rps"] * 60
        out.append(f"| {MODELS[m]['id']} | {cps:,.0f} | {itpm/1e6:,.1f} M | {otpm/1e6:,.2f} M |")
    out.append("")
    return "\n".join(out)


def growth_table(volumes=(1_000_000, 2_000_000, 5_000_000), keys=None):
    """How peak load, pods, tokens and cost grow with daily volume. Used by the production-readiness pages."""
    out = ["| Scenario | Requests/day | Peak RPS | Concurrent sessions | Agent pods at peak | "
           "HPA min (average load) | Tokens/min at peak | LLM cost/day |",
           "|---|---|---|---|---|---|---|---|"]
    for key in keys or SCENARIOS:
        original = SCENARIOS[key]["requests_per_day"]
        try:
            for v in volumes:
                SCENARIOS[key]["requests_per_day"] = v
                a = analyse(key)
                tpm = sum(m["inp"] + m["out"] for m in a["per_model"].values()) * a["peak_rps"] * 60
                avg_pods = max(3, math.ceil(a["avg_rps"] * a["s"]["p95_latency_s"]
                                            / SESSIONS_PER_ORCHESTRATOR_POD * POD_HEADROOM))
                out.append(f"| {key} | {v / 1e6:g}M | {a['peak_rps']:,.0f} | {a['concurrency']:,.0f} | {a['pods']} | "
                           f"{avg_pods} | {tpm / 1e6:,.0f} M | ${a['cost_per_day']:,.0f} |")
        finally:
            SCENARIOS[key]["requests_per_day"] = original
    return "\n".join(out)


if __name__ == "__main__":
    args = sys.argv[1:]
    if "--growth" in args:
        args.remove("--growth")
        volumes = (1_000_000, 2_000_000, 5_000_000)
        if "--rpd" in args:
            i = args.index("--rpd")
            volumes = tuple(int(x) for x in args[i + 1].split(","))
            del args[i:i + 2]
        print(growth_table(volumes, args or None))
        sys.exit(0)
    keys = sys.argv[1:] or list(SCENARIOS)
    for k in keys:
        if k not in SCENARIOS:
            sys.exit(f"unknown scenario {k!r}; choose from {', '.join(SCENARIOS)}")
        print(render(k))
