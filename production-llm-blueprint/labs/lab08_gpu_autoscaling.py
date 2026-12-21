"""Lab 8: GPU autoscaling on the queue, cold starts, and the warm pool that meets the SLO.

    python3 lab08_gpu_autoscaling.py
    python3 lab08_gpu_autoscaling.py --cold-start 6 --mine
"""

from _cli import bar, load, parser, table, title
from fixtures import MORNING


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--cold-start", type=int, default=3, help="minutes before a new GPU replica serves")
    p.add_argument("--slo-queue", type=float, default=10, help="largest queue you accept")
    a = p.parse_args(argv)
    lab = load("lab08", a.mine)

    title("Step 1: the morning peak (requests per minute)")
    for minute, n in enumerate(MORNING):
        print(f"  {minute:>2}  {n:>3}  {bar(n, max(MORNING), 40)}")

    title(f"Step 2: warm replicas against queue and cost (cold start {a.cold_start} min, 6 requests/min each)")
    rows = []
    for warm in range(1, 9):
        worst, steps = lab.simulate(MORNING, 6, warm, a.cold_start, 4, warm, 10)
        rows.append({"warm": warm, "largest queue": worst, "GPU minutes": steps,
                     "dollars ($2/GPU-hour)": lab.gpu_cost(steps, 1, 2.0)})
    table(rows, ["warm", "largest queue", "GPU minutes", "dollars ($2/GPU-hour)"])
    need = lab.min_warm_for_slo(MORNING, 6, a.cold_start, 4, 10, a.slo_queue)
    print(f"Smallest warm pool with a queue of at most {a.slo_queue:g}: {need}")
    print("Checkpoint: halve the cold start (bake weights into the image, keep nodes warm). What changes?")


if __name__ == "__main__":
    main()
