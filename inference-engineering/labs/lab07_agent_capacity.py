"""Lab 7: what an agent loop does to inference, and how many replicas a launch needs.

    python3 lab07_agent_capacity.py
    python3 lab07_agent_capacity.py --turns 20 --tool-result 3000 --requests-per-day 200000
"""

from _cli import parser, table, title
from infer import agent_load as al, hardware, models, simulator as sim


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--prefix", type=int, default=6_000, help="system prompt and tool definitions")
    p.add_argument("--turns", type=int, default=8, help="model calls per agent task")
    p.add_argument("--tool-result", type=int, default=1_200)
    p.add_argument("--output", type=int, default=250, help="output tokens per call")
    p.add_argument("--requests-per-day", type=int, default=100_000, help="agent tasks per day")
    p.add_argument("--peak", type=float, default=3.0, help="peak hour traffic / average traffic")
    a = p.parse_args(argv)
    task = al.AgentTask(system_and_tools=a.prefix, turns=a.turns, tool_result=a.tool_result, output_per_turn=a.output)
    m, g = models.get(a.model), hardware.get(a.gpu)

    title("Step 1: the context grows every turn")
    calls = al.calls(task)
    pf_off = al.prefill_seconds(task, m, g, prefix_cache=False, n_gpus=a.gpus)
    pf_on = al.prefill_seconds(task, m, g, prefix_cache=True, n_gpus=a.gpus)
    rows = [{"turn": c["turn"], "input_tokens": c["input"], "already_seen": c["cached_prefix"], "new": c["new"],
             "prefill_ms_no_cache": off * 1000, "prefill_ms_prefix_cache": on * 1000}
            for c, off, on in zip(calls, pf_off, pf_on)]
    table(rows, ["turn", "input_tokens", "already_seen", "new", "prefill_ms_no_cache", "prefill_ms_prefix_cache"])
    total_in = sum(c["input"] for c in calls)
    seen = sum(c["cached_prefix"] for c in calls)
    print(f"Checkpoint: {total_in:,} input tokens for {a.turns * a.output:,} output tokens. "
          f"{seen / total_in:.0%} of the input was already seen on an earlier turn.\n")

    title("Step 2: price of one agent task on the API")
    rows = []
    for model in ("claude-opus-5-5", "claude-sonnet-5-5", "claude-haiku-5-5"):
        off, on = al.api_cost(task, model, False), al.api_cost(task, model, True)
        rows.append({"model": model, "usd_no_caching": off["usd"], "usd_with_caching": on["usd"],
                     "usd_per_day_cached": on["usd"] * a.requests_per_day})
    table(rows, ["model", "usd_no_caching", "usd_with_caching", "usd_per_day_cached"])
    print("Routing easy steps to a smaller model and caching every call are the two biggest levers.\n")

    title(f"Step 3: replicas of {m.name} on {a.gpus}x {g.name} for {a.requests_per_day:,} tasks a day")
    avg_new = sum(c["new"] for c in calls[1:]) // max(1, len(calls) - 1)
    best = None
    for rate in (0.5, 1, 2, 3, 4, 6, 8, 12):
        work = sim.make_workload(300, rate, prompt_mean=avg_new, output_mean=a.output,
                                 shared_prefix=sum(c["input"] for c in calls) // len(calls), n_prefixes=8)
        r = sim.simulate(m, g, sim.EngineConfig(prefix_cache=True, n_gpus=a.gpus), work, slo=(1.0, 0.025))
        if r["slo_met_share"] >= 0.99:
            best = r
    if not best:
        print("One replica can't meet the SLO for this traffic. Try --gpus 2 or a smaller --prefix.")
        return
    f = al.fleet(a.requests_per_day, a.turns, a.output, a.peak, best["output_tokens_per_s"])
    table([{"calls_per_s_avg": f["avg_calls_per_s"], "output_tok_s_at_peak": f["peak_output_tps"],
            "replica_tok_s_in_SLO": best["output_tokens_per_s"], "replicas": f["replicas"]}],
          ["calls_per_s_avg", "output_tok_s_at_peak", "replica_tok_s_in_SLO", "replicas"])
    print("Checkpoint: size from throughput measured inside the SLO, then add headroom for failover.")
    print("Cross-check the API side with ../../tools/capacity_calculator.py from the repo.\n")


if __name__ == "__main__":
    main()
