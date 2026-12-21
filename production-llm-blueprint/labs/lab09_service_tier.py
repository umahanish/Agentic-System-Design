"""Lab 9: managed or cloud-native. Price Brightly Bank's answers both ways, then let the hard facts decide.

    python3 lab09_service_tier.py
    python3 lab09_service_tier.py --cached 0.9 --gpu-hourly 6 --mine
"""

from _cli import load, parser, table, title
from fixtures import COMPONENTS, PRICES, REDACTED, SELFHOST_EXTRA, VECTOR_OPTIONS, VECTOR_WEIGHTS


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--cached", type=float, default=0.7, help="share of input tokens read from the prompt cache")
    p.add_argument("--gpu-hourly", type=float, default=PRICES["gpu_hourly"], help="dollars per GPU-hour")
    p.add_argument("--per-replica", type=float, default=PRICES["per_replica"],
                   help="output tokens a second one replica serves (from your load test)")
    a = p.parse_args(argv)
    lab = load("lab09", a.mine)
    r = REDACTED

    title("Step 1: the managed model, billed per token (illustrative prices: use your own price list)")
    plain = lab.token_cost(r["turns"], r["in"], r["out"], PRICES["in"], PRICES["out"])
    cached = lab.token_cost(r["turns"], r["in"], r["out"], PRICES["in"], PRICES["out"], a.cached)
    print(f"{r['turns']:,} turns a month, {r['in']:,} input and {r['out']:,} output tokens each")
    print(f"  {'no prompt cache:':<26}${plain:,.0f} a month")
    print(f"  {f'{a.cached:.0%} of input cached:':<26}${cached:,.0f} a month")

    title("Step 2: the same turns on your own GPUs")
    replicas = lab.replicas_for(r["peak_out_per_s"], a.per_replica)
    own = lab.selfhost_cost(replicas, a.gpu_hourly, SELFHOST_EXTRA["platform"], SELFHOST_EXTRA["people"])
    print(f"{replicas} GPU replicas at ${a.gpu_hourly:g} an hour, plus platform and on-call: ${own:,.0f} a month")
    turns = lab.break_even_turns(r["in"], r["out"], PRICES["in"], PRICES["out"], own)
    print(f"The bills cross at about {turns:,} turns a month (no cache). Brightly runs {r['turns']:,}.")
    print("Checkpoint: on cost alone, self-hosting wins at this volume. Why does ADR-001 still send these turns to Claude?")

    title("Step 3: hard facts first, then money, then the default")
    facts = dict(COMPONENTS)
    facts["Answers for redacted turns"] = dict(facts["Answers for redacted turns"], managed_monthly=cached,
                                               selfhost_monthly=own)
    rows = []
    for name, known in facts.items():
        tier, why = lab.choose(known)
        rows.append({"component": name, "tier": tier, "reason": why})
    table(rows, ["component", "tier", "reason"])
    print("The open-weight model fails the full golden suite (ADR-001, option B), so cost cannot decide.")

    title("Step 4: a scoring matrix for the vector store (scores 1 to 5, weights from the team)")
    table([{"option": n, "total": s} for n, s in lab.rank(VECTOR_OPTIONS, VECTOR_WEIGHTS)], ["option", "total"])
    print("Checkpoint: set the portability weight to 0. Does the answer change, and should it?")


if __name__ == "__main__":
    main()
