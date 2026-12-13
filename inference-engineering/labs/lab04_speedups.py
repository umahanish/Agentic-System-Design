"""Lab 4: quantization, speculative decoding and prefix caching.

    python3 lab04_speedups.py
    python3 lab04_speedups.py --model llama-3.3-70b --alpha 0.6
"""

from _cli import parser, table, title
from infer import hardware, models, quantization as q, roofline, simulator as sim, speculative as spec


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--alpha", type=float, default=0.75, help="draft acceptance rate for speculative decoding")
    p.add_argument("--draft-cost", type=float, default=0.05, help="draft step cost as a share of a target step")
    a = p.parse_args(argv)
    m, g = models.get(a.model), hardware.get(a.gpu)

    title(f"Step 1: quantization shrinks the bytes every decode step reads ({m.name}, {g.name})")
    rows = []
    for d in ("bf16", "fp8", "int4"):
        n = max(a.gpus, q.gpus_needed(m, d, g.mem_gb))
        dc1 = roofline.decode(m, g, 1, 2_000, n_gpus=n, weight_dtype=d)
        dc64 = roofline.decode(m, g, 64, 2_000, n_gpus=n, weight_dtype=d)
        rows.append({"weights": d, "weights_GB": q.weights_gb(m, d), "gpus_needed": n,
                     "tok_s_batch1": dc1["tokens_per_s_per_seq"], "tok_s_batch64": dc64["tokens_per_s_total"]})
    table(rows, ["weights", "weights_GB", "gpus_needed", "tok_s_batch1", "tok_s_batch64"])

    w = q.fake_weights(8192)
    rows = []
    for bits, group in ((8, None), (4, None), (4, 128), (4, 32)):
        e = q.error(w, q.quantize(w, bits, group))
        rows.append({"bits": bits, "scales": "one per tensor" if group is None else f"one per {group} weights",
                     "relative_error": f"{e['relative']:.1%}"})
    table(rows, ["bits", "scales", "relative_error"])
    print("Checkpoint: int4 with one scale is ruined by a few outliers; per-group scales fix most of it.\n")

    title(f"Step 2: speculative decoding (acceptance {a.alpha}, draft cost {a.draft_cost})")
    rows = []
    for k in (1, 2, 3, 4, 6, 8):
        mc = spec.simulate(a.alpha, k)
        rows.append({"draft_tokens_k": k, "tokens_per_pass": spec.expected_tokens(a.alpha, k),
                     "simulated": mc["tokens_per_pass"], "speedup": spec.speedup(a.alpha, k, a.draft_cost)})
    table(rows, ["draft_tokens_k", "tokens_per_pass", "simulated", "speedup"])
    k, s = spec.best_k(a.alpha, a.draft_cost)
    print(f"Checkpoint: best k is {k} for a {s:.2f}x speed-up. Try --alpha 0.4 --draft-cost 0.3: the speed-up almost disappears.\n")

    title("Step 3: prefix caching for requests that share a 3,000-token system prompt")
    work = sim.make_workload(300, 8, prompt_mean=800, shared_prefix=3_000, n_prefixes=2)
    rows = []
    for on in (False, True):
        r = sim.simulate(m, g, sim.EngineConfig(prefix_cache=on, n_gpus=a.gpus), work)
        rows.append({"prefix_cache": "on" if on else "off", "ttft_p50_s": r["ttft_p50"], "ttft_p99_s": r["ttft_p99"],
                     "tok_per_s": r["output_tokens_per_s"], "prompt_tokens_reused": r["prefix_hit_tokens"]})
    table(rows, ["prefix_cache", "ttft_p50_s", "ttft_p99_s", "tok_per_s", "prompt_tokens_reused"])
    print("Checkpoint: the shared prefix is computed once and reused, so TTFT falls and the GPU has time for more users.\n")


if __name__ == "__main__":
    main()
