"""Lab 1: where the time goes when a model answers.

    python3 lab01_prefill_decode.py
    python3 lab01_prefill_decode.py --model llama-3.3-70b --gpus 2 --dtype fp8
"""

from _cli import parser, table, title
from infer import hardware, models, roofline


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--prompt", type=int, default=2000)
    p.add_argument("--output", type=int, default=300)
    p.add_argument("--dtype", default="bf16", choices=["bf16", "fp8", "int4"])
    a = p.parse_args(argv)
    m, g = models.get(a.model), hardware.get(a.gpu)
    kw = {"n_gpus": a.gpus, "weight_dtype": a.dtype}

    title(f"Step 1: one request on {a.gpus}x {g.name}, {m.name} ({a.dtype})")
    one = roofline.single_request(m, g, a.prompt, a.output, **kw)
    pf = roofline.prefill(m, g, a.prompt, **kw)
    dc = roofline.decode(m, g, 1, a.prompt + a.output // 2, **kw)
    table([
        {"phase": f"prefill ({a.prompt} prompt tokens)", "ms": pf["seconds"] * 1000,
         "flops_per_byte": pf["intensity"], "bound": pf["bound"]},
        {"phase": "decode (1 token)", "ms": dc["seconds"] * 1000,
         "flops_per_byte": dc["intensity"], "bound": dc["bound"]},
    ], ["phase", "ms", "flops_per_byte", "bound"])
    ridge = g.ridge_point("fp8" if a.dtype != "bf16" else "bf16")
    print(f"Ridge point of {g.name}: {ridge:.0f} FLOPs per byte. Above it you wait on maths, below it on memory.")
    print(f"TTFT {one['ttft_s']*1000:.0f} ms, TPOT {one['tpot_s']*1000:.1f} ms, whole answer {one['e2e_s']:.2f} s.")
    print(f"Checkpoint: decode is about {one['e2e_s']/one['ttft_s']:.0f}x the prefill time for this request.\n")

    title("Step 2: prefill time grows with the prompt")
    rows = []
    for n in (128, 512, 2_000, 8_000, 32_000, 128_000):
        r = roofline.prefill(m, g, n, **kw)
        rows.append({"prompt_tokens": n, "ttft_ms": r["seconds"] * 1000, "bound": r["bound"]})
    table(rows, ["prompt_tokens", "ttft_ms", "bound"])

    title("Step 3: decode batch size, the one free lunch")
    rows = []
    for b in (1, 4, 16, 64, 256):
        r = roofline.decode(m, g, b, 2_000, **kw)
        rows.append({"batch": b, "step_ms": r["seconds"] * 1000, "tok_s_per_user": r["tokens_per_s_per_seq"],
                     "tok_s_total": r["tokens_per_s_total"], "bound": r["bound"]})
    table(rows, ["batch", "step_ms", "tok_s_per_user", "tok_s_total", "bound"])
    b1, b64 = rows[0], rows[3]
    print(f"Checkpoint: batch 64 gives {b64['tok_s_total']/b1['tok_s_total']:.0f}x the total throughput of batch 1,")
    print(f"while each user keeps {b64['tok_s_per_user']/b1['tok_s_per_user']:.0%} of their speed. That trade is why servers batch.\n")


if __name__ == "__main__":
    main()
