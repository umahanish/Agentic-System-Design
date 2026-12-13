"""Lab 6: what a request costs on the Claude API and on GPUs you run.

    python3 lab06_cost.py
    python3 lab06_cost.py --gpu-hour 2.20 --utilization 0.4

API prices: Claude pricing page, checked December 13, 2026. GPU hourly prices vary
by cloud and contract, so --gpu-hour is your input, not a fact. The default is an
example only.
"""

from _cli import parser, table, title
from infer import costs, hardware, models, simulator as sim


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--prefix", type=int, default=6_000, help="stable prompt prefix (system prompt, tools)")
    p.add_argument("--fresh", type=int, default=2_000, help="new prompt tokens per request")
    p.add_argument("--output", type=int, default=500)
    p.add_argument("--gpu-hour", type=float, default=3.00, help="USD per GPU hour (example default)")
    p.add_argument("--utilization", type=float, default=0.6, help="share of paid hours that serve traffic")
    a = p.parse_args(argv)

    title(f"Step 1: API cost per 1,000 requests ({a.prefix:,} cached prefix + {a.fresh:,} new input, {a.output} output)")
    rows = []
    for model in costs.API_PRICES:
        plain = costs.api_cost(model, a.prefix + a.fresh, a.output)
        cached = costs.api_cost(model, a.fresh, a.output, cache_read=a.prefix)
        both = costs.api_cost(model, a.fresh, a.output, cache_read=a.prefix, batch=True)
        rows.append({"model": model, "plain_usd": plain * 1000, "cached_usd": cached * 1000,
                     "cached_and_batch_usd": both * 1000, "saved": f"{1 - both / plain:.0%}"})
    table(rows, ["model", "plain_usd", "cached_usd", "cached_and_batch_usd", "saved"])
    print("Cached assumes the prefix is already in the cache (reads only). The first request writes it at 1.25x.")
    print(f"A 5-minute cache write pays for itself after {costs.cache_break_even('claude-sonnet-5-5'):.2f} reads, "
          "so one reuse is enough. Batch halves the price for work that can wait up to 24 hours.\n")

    m, g = models.get(a.model), hardware.get(a.gpu)
    title(f"Step 2: the same traffic on your own {a.gpus}x {g.name} running {m.name}")
    best = None
    for rate in (0.5, 1, 1.5, 2, 2.5, 3, 4, 6, 8, 12):
        work = sim.make_workload(300, rate, prompt_mean=a.fresh, output_mean=a.output, shared_prefix=a.prefix)
        r = sim.simulate(m, g, sim.EngineConfig(prefix_cache=True, n_gpus=a.gpus), work, slo=(1.0, 0.025))
        if r["slo_met_share"] >= 0.99:
            best = (rate, r)
    if not best:
        print("This replica can't meet a 1 s TTFT and 25 ms TPOT even at 1 request per second. Add GPUs.")
        return
    rate, r = best
    usd_per_s = a.gpu_hour * a.gpus / 3600
    per_1000 = usd_per_s / (rate * a.utilization) * 1000
    table([{"max_req_per_s_in_SLO": rate, "tok_per_s": r["output_tokens_per_s"],
            "usd_per_1000_requests": per_1000,
            "usd_per_month_one_replica": costs.monthly_self_hosted(a.gpu_hour, a.gpus, 1)}],
          ["max_req_per_s_in_SLO", "tok_per_s", "usd_per_1000_requests", "usd_per_month_one_replica"])
    print(f"At ${a.gpu_hour:.2f} per GPU hour and {a.utilization:.0%} utilization. Try --utilization 0.2: idle GPUs still bill.")
    print("This compares cost only. An open 8B model and Claude are not the same quality:")
    print("compare against the cheapest API model that passes your evals, and add the people who run the cluster.\n")


if __name__ == "__main__":
    main()
