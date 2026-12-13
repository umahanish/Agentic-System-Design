"""Lab 3: batching and scheduling with a small serving simulator.

    python3 lab03_batching.py
    python3 lab03_batching.py --rate 12 --requests 400
"""

from _cli import parser, table, title
from infer import hardware, models, simulator as sim


def row(name, r):
    return {"setup": name, "ttft_p50_s": r["ttft_p50"], "ttft_p99_s": r["ttft_p99"],
            "tpot_p50_ms": r["tpot_p50"] * 1000, "e2e_p50_s": r["e2e_p50"],
            "tok_per_s": r["output_tokens_per_s"], "preempt": r["preemptions"]}


COLS = ["setup", "ttft_p50_s", "ttft_p99_s", "tpot_p50_ms", "e2e_p50_s", "tok_per_s", "preempt"]


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--rate", type=float, default=6.0, help="requests per second")
    p.add_argument("--requests", type=int, default=300)
    p.add_argument("--max-batch", type=int, default=64)
    a = p.parse_args(argv)
    m, g = models.get(a.model), hardware.get(a.gpu)
    work = sim.make_workload(a.requests, a.rate)
    base = dict(n_gpus=a.gpus, max_batch=a.max_batch)

    title(f"Step 1: static vs continuous batching, {a.requests} requests at {a.rate}/s on {m.name}")
    rows = []
    for name, cfg in [
        ("static batches", sim.EngineConfig(scheduler="static", chunked_prefill=False, **base)),
        ("continuous", sim.EngineConfig(scheduler="continuous", chunked_prefill=False, **base)),
        ("continuous + chunked prefill", sim.EngineConfig(scheduler="continuous", chunked_prefill=True, **base)),
    ]:
        rows.append(row(name, sim.simulate(m, g, cfg, work)))
    table(rows, COLS)
    print("Checkpoint: static batching makes new requests wait for the whole batch to finish,")
    print("so TTFT jumps from milliseconds to seconds. Continuous batching admits work every step.\n")

    title("Step 2: paged attention when memory is tight (KV pool forced to 60,000 tokens)")
    busy = sim.make_workload(a.requests * 2, a.rate * 3)
    rows = []
    for name, paged in (("contiguous, reserve 1024 output", False), ("paged, 16-token blocks", True)):
        cfg = sim.EngineConfig(paged=paged, kv_tokens_override=60_000, **base)
        rows.append(row(name, sim.simulate(m, g, cfg, busy)))
    table(rows, COLS)
    print("Checkpoint: paging fits more sequences into the same memory, so more decode in each step")
    print("and requests wait less in the queue.\n")


if __name__ == "__main__":
    main()
