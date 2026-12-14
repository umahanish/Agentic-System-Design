"""Lab 9: token economics. Utility, demand, supply and monetization for one AI product, from tokens to margin.

    python3 lab09_token_economics.py
    python3 lab09_token_economics.py --users 20000 --seat-price 8
    python3 lab09_token_economics.py --tasks-per-session 6 --gpu-hour 2.20

The product: an IT service desk assistant sold per seat to customer companies, with four use cases
(see infer/economics.py). Every value, usage and price-per-seat figure is an example input: replace
it with your own. Claude API prices: Claude pricing page, checked December 14, 2026.
GPU hourly prices vary by cloud and contract, so --gpu-hour is your input, not a fact.
"""

from _cli import parser, table, title
from infer import economics as econ, hardware, models, simulator as sim

PLANS = [("single", "Sonnet 5.5 for everything, no caching"),
         ("cached", "Sonnet 5.5 for everything, caching on"),
         ("routed", "cheapest passing model per use case, caching on"),
         ("batched", "routed, plus Batch API for the nightly report")]


def short(model: str) -> str:
    return model.replace("claude-", "").replace("-5-5", " 5.5").replace("-5-2", " 5.2")


def replica_throughput(cases, a) -> dict | None:
    """Output tokens per second one self-hosted replica gives inside the SLO, for the small-model use cases."""
    small = [uc for uc in cases if uc.small_model_ok]
    weight = sum(uc.share for uc in small) or 1.0
    prefix = round(sum(uc.task.system_and_tools * uc.share for uc in small) / weight)
    fresh = round(sum(uc.task.user_task * uc.share for uc in small) / weight)
    out = round(sum(uc.task.output_per_turn * uc.share for uc in small) / weight)
    m, g = models.get(a.model), hardware.get(a.gpu)
    best = None
    for rate in (1, 2, 4, 6, 8, 12, 16, 24, 32):
        work = sim.make_workload(300, rate, prompt_mean=fresh, output_mean=out, shared_prefix=prefix, n_prefixes=2)
        r = sim.simulate(m, g, sim.EngineConfig(prefix_cache=True, n_gpus=a.gpus), work, slo=(1.0, 0.025))
        if r["slo_met_share"] < 0.99:
            break                      # past the knee
        best = r
    return best


def step_utility(cases) -> None:
    title("Step 1 (utility): what a task is worth, and which model gives the most value after token cost")
    rows = []
    for uc in cases:
        tok = econ.tokens_per_task(uc)
        chosen = econ.net_value(uc, uc.model, uc.success_rate)
        alt = econ.net_value(uc, uc.alt_model, uc.alt_success)
        rows.append({"use_case": uc.name, "tokens_per_task": tok["input"] + tok["output"],
                     "value_per_task": econ.value_per_task(uc), "value_per_mtok": econ.value_per_mtok(uc),
                     "model": short(uc.model), "cost_per_task": econ.cost_per_task(uc),
                     "net_value": chosen, "alt_model": short(uc.alt_model), "alt_net_value": alt,
                     "keep": short(uc.model) if chosen >= alt else short(uc.alt_model)})
    table(rows, ["use_case", "tokens_per_task", "value_per_task", "value_per_mtok", "model", "cost_per_task",
                 "net_value", "alt_model", "alt_net_value", "keep"])
    print("value_per_task = success rate x value of one success (example values). value_per_mtok is the most this")
    print("use case could pay per million tokens and still break even for the user. net_value = value - token cost.")
    print("Checkpoint: the value per million tokens differs by more than 10x between use cases, and token cost is")
    print("a small share of value everywhere. So the success rate on your evals decides the model, not its price:")
    print("a cheaper model wins only when it succeeds as often.\n")


def step_demand(cases, d, a) -> tuple[dict, dict]:
    title(f"Step 2 (demand): volume and velocity for {a.users:,} users")
    dm = econ.demand(cases, d)
    per_day = econ.tasks_per_day(cases, d)
    rows = [{"use_case": uc.name, "tasks_per_day": round(per_day[uc.name]),
             "input_tokens_per_day": per_day[uc.name] * econ.tokens_per_task(uc)["input"],
             "output_tokens_per_day": per_day[uc.name] * econ.tokens_per_task(uc)["output"]} for uc in cases]
    table(rows, ["use_case", "tasks_per_day", "input_tokens_per_day", "output_tokens_per_day"])
    print(f"Users x sessions x tasks per session = {a.users * a.sessions * a.tasks_per_session:,.0f} interactive tasks a day,"
          f" plus {a.retry_rate:.0%} retries.")
    print(f"Peak hour ({a.peak:g}x average): {dm['peak_input_per_min']:,.0f} input and {dm['peak_output_per_min']:,.0f} "
          "output tokens per minute.")
    print("Compare these with the tokens-per-minute rate limits of your API tier before launch.\n")
    rows = [{"month": r["month"], "users": r["users"], "tasks_per_day": round(r["tasks_per_day"]),
             "tokens_per_day": r["input_per_day"] + r["output_per_day"], "avg_tokens_per_s": r["avg_tokens_per_s"],
             "peak_output_tok_s": r["peak_output_per_s"]} for r in econ.forecast(cases, d, a.months)]
    table(rows, ["month", "users", "tasks_per_day", "tokens_per_day", "avg_tokens_per_s", "peak_output_tok_s"])
    print(f"Checkpoint: {a.growth:.0%} user growth a month multiplies demand by "
          f"{(1 + a.growth) ** (a.months - 1):.1f}x in {a.months} months. Input is "
          f"{dm['input_per_day'] / dm['output_per_day']:.0f}x output: agents re-read their history (lesson 7).\n")
    return dm, per_day


def step_supply(cases, d, a, dm, per_day) -> tuple[dict, float]:
    title("Step 3 (supply): what each supply plan costs for the same demand")
    tokens_month = (dm["input_per_day"] + dm["output_per_day"]) * econ.DAYS_PER_MONTH
    tasks_month = dm["tasks_per_day"] * econ.DAYS_PER_MONTH
    plan_usd = {}
    rows = []
    for key, label in PLANS:
        usd = sum(econ.plan_cost(cases, d, key).values()) * econ.DAYS_PER_MONTH
        plan_usd[key] = usd
        rows.append({"plan": label, "usd_per_month": usd, "usd_per_task": usd / tasks_month,
                     "usd_per_mtok": usd / tokens_month * 1e6, "vs_first_plan": f"{usd / plan_usd['single']:.0%}"})
    table(rows, ["plan", "usd_per_month", "usd_per_task", "usd_per_mtok", "vs_first_plan"])
    print("usd_per_mtok is the blended cost of one million tokens across all use cases. Caching cuts the agent's")
    print("re-read input; routing moves easy use cases to a small model; Batch halves work that can wait.\n")

    small = [uc for uc in cases if uc.small_model_ok]
    best = replica_throughput(cases, a)
    m, g = models.get(a.model), hardware.get(a.gpu)
    if best:
        out_day = sum(per_day[uc.name] * econ.tokens_per_task(uc)["output"] for uc in small)
        avg_tps = out_day / econ.SECONDS_PER_DAY
        fleet = econ.self_hosted_fleet(avg_tps * a.peak, avg_tps, best["output_tokens_per_s"], a.gpu_hour, a.gpus)
        api = sum(v for k, v in econ.plan_cost(cases, d, "batched").items() if k in {uc.name for uc in small})
        names = " and ".join(uc.name for uc in small)
        print(f"Self-host {names} on {m.name} ({a.gpus}x {g.name} per replica, ${a.gpu_hour:.2f} per GPU hour):")
        table([{"replica_tok_s_in_SLO": best["output_tokens_per_s"], "peak_tok_s_needed": avg_tps * a.peak,
                "replicas_with_spare": fleet["replicas"], "utilization": f"{fleet['utilization']:.1%}",
                "self_hosted_usd_month": fleet["usd_per_day"] * econ.DAYS_PER_MONTH,
                "api_usd_month": api * econ.DAYS_PER_MONTH}],
              ["replica_tok_s_in_SLO", "peak_tok_s_needed", "replicas_with_spare", "utilization",
               "self_hosted_usd_month", "api_usd_month"])
        print("Availability means one spare replica for failover, so you pay for at least two even at low traffic.")
        print("Checkpoint: at this volume the GPUs sit mostly idle and the small Claude model costs far less.")
        print("Try --users 500000, then add --peak 1.5 --gpu-hour 1.50: flat traffic and cheap GPU hours are what")
        print("make self-hosting win. The table leaves out the people who run the cluster.\n")
    else:
        print(f"One replica of {m.name} on {a.gpus}x {g.name} can't meet the SLO for these use cases. Try --gpus 2.\n")
    return plan_usd, tasks_month


def step_monetization(cases, d, pr, a, plan_usd, tasks_month) -> None:
    title(f"Step 4 (monetization): {a.users:,} seats at ${a.seat_price:.2f} a month")
    revenue = a.users * a.seat_price
    rows = [{"plan": label, "revenue_month": revenue, "token_cost_month": plan_usd[key],
             "gross_margin": f"{econ.gross_margin(revenue, plan_usd[key]):.0%}"} for key, label in PLANS]
    table(rows, ["plan", "revenue_month", "token_cost_month", "gross_margin"])
    print(f"Gross margin here is after token cost only, before hosting, support and people. Target: {a.target_margin:.0%}.\n")

    segs = econ.segments(cases, d, pr, econ.plan_cost(cases, d, "batched"))
    table([{"segment": s["segment"], "share_of_users": f"{s['share_of_users']:.0%}",
            "usage_x_average": s["usage_x_average"], "token_cost_per_month": s["token_cost_per_month"],
            "seat_price": s["seat_price"], "margin": f"{s['margin']:.0%}"} for s in segs],
          ["segment", "share_of_users", "usage_x_average", "token_cost_per_month", "seat_price", "margin"])
    avg_task = plan_usd["batched"] / tasks_month
    print(f"A flat seat price hides the heavy users. On the batched plan an average task costs ${avg_task:.4f}, so a seat")
    print(f"at ${a.seat_price:.2f} breaks even at {econ.break_even_tasks(a.seat_price, avg_task):,} tasks a month.\n")

    rows = []
    for uc in cases:
        cost = econ.cost_per_task(uc, batch=uc.batchable)
        rows.append({"use_case": uc.name, "cost_per_task": cost,
                     "price_for_target_margin": econ.cost_plus_price(cost, a.target_margin),
                     "value_per_task": econ.value_per_task(uc)})
    table(rows, ["use_case", "cost_per_task", "price_for_target_margin", "value_per_task"])
    print("A usage price sits between cost and value: at least cost / (1 - target margin), at most what the task is")
    print("worth to the user. Common choices: seats with a fair-use limit, seats plus a price per agent task, or a")
    print("price per resolved ticket. Internal platforms use the same numbers to charge back teams.")
    print("Checkpoint: which plan and price model keep the power users above the target margin?\n")


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--users", type=int, default=5_000, help="paying seats today")
    p.add_argument("--sessions", type=float, default=2.0, help="sessions per user per day")
    p.add_argument("--tasks-per-session", type=float, default=3.0)
    p.add_argument("--peak", type=float, default=3.0, help="busiest hour / average hour")
    p.add_argument("--retry-rate", type=float, default=0.05, help="share of tasks run again")
    p.add_argument("--growth", type=float, default=0.15, help="user growth per month")
    p.add_argument("--months", type=int, default=6, help="months to forecast")
    p.add_argument("--seat-price", type=float, default=10.0, help="USD per seat per month")
    p.add_argument("--target-margin", type=float, default=0.70, help="gross margin you want after token cost")
    p.add_argument("--gpu-hour", type=float, default=3.00, help="USD per GPU hour (example default)")
    a = p.parse_args(argv)

    cases = econ.service_desk_use_cases()
    d = econ.Demand(a.users, a.sessions, a.tasks_per_session, a.peak, a.retry_rate, a.growth)
    pr = econ.Pricing(a.seat_price, a.target_margin)

    step_utility(cases)
    dm, per_day = step_demand(cases, d, a)
    plan_usd, tasks_month = step_supply(cases, d, a, dm, per_day)
    step_monetization(cases, d, pr, a, plan_usd, tasks_month)


if __name__ == "__main__":
    main()
