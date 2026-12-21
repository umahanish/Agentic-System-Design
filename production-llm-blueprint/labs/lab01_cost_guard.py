"""Lab 1: cost guard and teardown. What the dev setup costs, when the budget alerts fire, and the order
to take it all down.

    python3 lab01_cost_guard.py
    python3 lab01_cost_guard.py --budget 200 --mine
"""

from _cli import load, parser, table, title
from fixtures import DEV_ITEMS, TEARDOWN


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--budget", type=float, default=300, help="monthly budget in dollars")
    a = p.parse_args(argv)
    lab = load("lab01", a.mine)

    title("Step 1: a month of the dev environment (illustrative prices: use your cloud's calculator)")
    table([{"item": n, "per hour": r, "count": c, "hours": h, "dollars": r * c * h} for n, r, c, h in DEV_ITEMS],
          ["item", "per hour", "count", "hours", "dollars"])
    total = lab.monthly_cost(DEV_ITEMS)
    print(f"Total: ${total:,.2f} a month")

    title("Step 2: the same GPU, left running when nobody uses it")
    print(f"3 GPUs idle 16 hours a day for a month: ${lab.idle_gpu_cost(1.0, 3, 16):,.0f}")
    print("Checkpoint: that is why the dev GPU pool scales to zero, and why the NodePool has a GPU limit.")

    title(f"Step 3: budget alerts on a ${a.budget:,.0f} budget")
    daily = total / 30
    for pct, dollars in zip([50, 80, 100], lab.budget_alerts(a.budget, [50, 80, 100])):
        print(f"  {pct:>3}% = ${dollars:,.0f}, reached on day {lab.alert_day(a.budget, daily, pct)} at ${daily:,.2f} a day")

    title("Step 4: teardown order (dependents first)")
    for i, name in enumerate(lab.teardown_order(TEARDOWN), 1):
        print(f"  {i}. {name}")
    print("Checkpoint: why must the Kubernetes Services go before terraform destroy? (They made load balancers.)")


if __name__ == "__main__":
    main()
