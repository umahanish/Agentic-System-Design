"""Lab 8: long-horizon tasks, compounding reliability, the 50% time horizon and pairwise grading.

    python3 lab08_long_horizon.py
    python3 lab08_long_horizon.py --target 0.8
"""

import math

from _cli import bar, parser, table, title
from sia import horizon
from sia.data import LONG_TASKS, PAIRWISE


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--target", type=float, default=0.5, help="success chance a long task must reach")
    a = p.parse_args(argv)

    title("Step 1: every step must succeed, so reliability compounds")
    rows = []
    for ps in (0.999, 0.99, 0.95, 0.90):
        rows.append({"per step": ps, "10 steps": horizon.chain_success(ps, 10), "50 steps": horizon.chain_success(ps, 50),
                     "200 steps": horizon.chain_success(ps, 200), f"max steps at {a.target:.0%}": horizon.max_steps(ps, a.target)})
    table(rows, ["per step", "10 steps", "50 steps", "200 steps", f"max steps at {a.target:.0%}"])
    print("Checkpoint: 95% per step sounds good. How long a task can it finish half the time?")

    title("Step 2: the 50% time horizon (success against how long the task takes a skilled person)")
    for name, results in LONG_TASKS.items():
        a_, b_ = horizon.fit_logistic(results)
        h = horizon.horizon_minutes(a_, b_)
        print(f"\n  {name}: P(success) = sigmoid({a_:.2f} log2(minutes) + {b_:.2f}), 50% horizon {h:.0f} minutes")
        for m in (1, 4, 15, 60, 240):
            s = horizon.sigmoid(a_ * math.log2(m) + b_)
            print(f"    {m:>3} min task  {s:6.1%}  {bar(s, 1, 30)}")
    print("\nCheckpoint: why fit against log2(minutes) and not minutes?")

    title("Step 3: pairwise grading against a professional's deliverable")
    w = horizon.win_rate(PAIRWISE)
    print(f"  {len(PAIRWISE)} comparisons: {PAIRWISE.count('win')} wins, {PAIRWISE.count('tie')} ties, "
          f"{PAIRWISE.count('loss')} losses. Win rate {w:.1%} (a tie counts half).")
    print("Graders see both deliverables side by side, without knowing which is the agent's.")
    print("Design: measure your agent on tasks of known length from your own work, and grade outcomes, not steps.")


if __name__ == "__main__":
    main()
