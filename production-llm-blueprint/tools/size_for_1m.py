#!/usr/bin/env python3
"""Size Brightly Bank for 1 million customers (blueprint step 14), from assumptions you can change.

    python3 production-llm-blueprint/tools/size_for_1m.py
    python3 production-llm-blueprint/tools/size_for_1m.py --users 2000000 --peak 8

It reuses the sizing functions from the Problem to Production playbook's lab 3 (Little's law, headroom,
zone-safe replicas), so the numbers here and there come from the same code. Every assumption is a flag:
replace them with your own measurements (the load test in step 14 gives seconds per turn and the
requests one replica serves). Standard library only.
"""

from __future__ import annotations

import argparse
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "p2p_lab03", ROOT / "problem-to-production" / "labs" / "solutions" / "lab03.py")
sizing = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sizing)


def plan(a) -> list[tuple[str, str]]:
    rps = sizing.peak_rps(a.users, a.active_share, a.sessions, a.turns, a.peak)
    inflight = sizing.concurrency(rps, a.seconds_per_turn)
    agent_pods = sizing.replicas_needed(inflight, a.sessions_per_pod, a.headroom)
    self_hosted_rps = rps * a.self_hosted_share
    vllm = sizing.zone_safe_replicas(sizing.replicas_needed(self_hosted_rps, a.rps_per_gpu, a.headroom), 3)
    managed_rps = rps * (1 - a.self_hosted_share)
    input_tpm = managed_rps * 60 * a.calls_per_turn * a.input_tokens
    output_tpm = managed_rps * 60 * a.calls_per_turn * a.output_tokens
    return [
        ("Customers", f"{a.users:,}"),
        ("Turns a day", f"{a.users * a.active_share * a.sessions * a.turns:,.0f}"),
        ("Peak turns a second", f"{rps:,.0f}"),
        ("Turns in flight at peak (Little's law)", f"{inflight:,.0f}"),
        ("Agent pods at peak (HPA max)", f"{agent_pods}"),
        ("Turns a second on the self-hosted model", f"{self_hosted_rps:,.1f}"),
        ("vLLM GPU replicas, zone-safe over 3 zones", f"{vllm}"),
        ("Managed Claude: input tokens a minute at peak", f"{input_tpm / 1e6:,.1f} M"),
        ("Managed Claude: output tokens a minute at peak", f"{output_tpm / 1e6:,.2f} M"),
    ]


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--users", type=int, default=1_000_000)
    ap.add_argument("--active-share", type=float, default=0.2, help="share of customers who use it on a day")
    ap.add_argument("--sessions", type=float, default=1.5, help="sessions per active customer a day")
    ap.add_argument("--turns", type=float, default=6, help="turns per session")
    ap.add_argument("--peak", type=float, default=6, help="busiest minute / average (banking: payday)")
    ap.add_argument("--seconds-per-turn", type=float, default=4, help="measured time a turn is in flight")
    ap.add_argument("--sessions-per-pod", type=float, default=50, help="MAX_INFLIGHT of one agent pod")
    ap.add_argument("--headroom", type=float, default=0.33, help="spare share for spikes, deploys and a lost zone")
    ap.add_argument("--self-hosted-share", type=float, default=0.05, help="turns that must stay in-country (card data)")
    ap.add_argument("--rps-per-gpu", type=float, default=2.0, help="turns a second one vLLM replica meets the SLO at")
    ap.add_argument("--calls-per-turn", type=float, default=2.5, help="model calls per turn (router, agent, checks)")
    ap.add_argument("--input-tokens", type=float, default=6000, help="input tokens per call (before caching)")
    ap.add_argument("--output-tokens", type=float, default=300)
    a = ap.parse_args(argv)
    rows = plan(a)
    width = max(len(k) for k, _ in rows)
    print("Brightly Bank sizing (change any assumption with a flag; see --help)\n")
    for k, v in rows:
        print(f"  {k.ljust(width)}  {v:>10}")
    print("\nCompare the token numbers with your Bedrock, Foundry or Gemini platform quota, and ask for more weeks before launch.")


if __name__ == "__main__":
    main()
