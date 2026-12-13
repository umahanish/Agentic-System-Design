"""Lab 5: latency metrics, SLOs and the load where a server stops keeping its promise.

    python3 lab05_metrics.py
    python3 lab05_metrics.py --ttft-slo 0.5 --tpot-slo 0.02
"""

from _cli import parser, table, title
from infer import hardware, models, simulator as sim


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--ttft-slo", type=float, default=1.0, help="seconds to first token")
    p.add_argument("--tpot-slo", type=float, default=0.025, help="seconds per output token")
    p.add_argument("--requests", type=int, default=400)
    a = p.parse_args(argv)
    m, g = models.get(a.model), hardware.get(a.gpu)

    title(f"Load test: {m.name} on {a.gpus}x {g.name}, SLO TTFT <= {a.ttft_slo}s and TPOT <= {a.tpot_slo*1000:.0f}ms")
    rows = []
    for rate in (2, 4, 8, 12, 16, 20, 24):
        r = sim.simulate(m, g, sim.EngineConfig(n_gpus=a.gpus), sim.make_workload(a.requests, rate),
                         slo=(a.ttft_slo, a.tpot_slo))
        rows.append({"req_per_s": rate, "ttft_p50_s": r["ttft_p50"], "ttft_p99_s": r["ttft_p99"],
                     "tpot_p50_ms": r["tpot_p50"] * 1000, "tpot_p99_ms": r["tpot_p99"] * 1000,
                     "tok_per_s": r["output_tokens_per_s"], "met_slo": f"{r['slo_met_share']:.0%}",
                     "goodput_rps": r["goodput_rps"], "_share": r["slo_met_share"]})
    table(rows, ["req_per_s", "ttft_p50_s", "ttft_p99_s", "tpot_p50_ms", "tpot_p99_ms", "tok_per_s", "met_slo",
                 "goodput_rps"])
    ok = [r["req_per_s"] for r in rows if r["_share"] >= 0.99]
    if ok:
        print(f"Checkpoint: this replica keeps 99% of requests inside the SLO up to about {max(ok)} requests per second.")
    else:
        print("Checkpoint: no load level met the SLO for 99% of requests. Loosen the SLO or add GPUs.")
    print("Past that point throughput still rises, but p99 TTFT explodes as requests queue.")
    print("Plan capacity from goodput at your SLO, not from peak tokens per second.\n")


if __name__ == "__main__":
    main()
