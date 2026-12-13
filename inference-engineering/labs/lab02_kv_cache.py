"""Lab 2: the KV cache decides how many people one GPU can serve.

    python3 lab02_kv_cache.py
    python3 lab02_kv_cache.py --model llama-3.3-70b --gpus 2 --weight-dtype fp8 --kv-dtype fp8
"""

import random

from _cli import parser, table, title
from infer import hardware, kvcache, models


def main(argv=None):
    p = parser(__doc__.splitlines()[0])
    p.add_argument("--weight-dtype", default="bf16", choices=["bf16", "fp8", "int4"])
    p.add_argument("--kv-dtype", default="bf16", choices=["bf16", "fp8"])
    a = p.parse_args(argv)
    m, g = models.get(a.model), hardware.get(a.gpu)

    title("Step 1: KV cache bytes per token")
    rows = []
    for key in ("llama-3.1-8b", "llama-8b-mha", "llama-3.3-70b"):
        mm = models.get(key)
        rows.append({"model": mm.name, "kv_heads": mm.kv_heads, "KiB_per_token": mm.kv_bytes_per_token("bf16") / 1024,
                     "GB_for_128k_tokens": mm.kv_bytes_per_token("bf16") * 128_000 / 1e9})
    table(rows, ["model", "kv_heads", "KiB_per_token", "GB_for_128k_tokens"])
    print("Checkpoint: grouped-query attention (8 KV heads instead of 32) cuts the KV cache to a quarter.\n")

    title(f"Step 2: memory budget on {a.gpus}x {g.name} for {m.name}")
    b = kvcache.memory_budget(m, g, a.gpus, a.weight_dtype)
    table([{"part": k, "GB": b[k] / 1e9} for k in ("usable", "weights", "reserve", "kv")], ["part", "GB"])
    if not b["fits"]:
        print("The weights do not fit. Try --gpus 2, or --weight-dtype fp8.\n")
        return
    rows = []
    for ctx in (2_000, 8_000, 32_000, 128_000):
        rows.append({"context_tokens": ctx,
                     "max_users_at_once": kvcache.max_concurrent(m, g, ctx, a.gpus, a.weight_dtype, a.kv_dtype)})
    table(rows, ["context_tokens", "max_users_at_once"])
    print("Checkpoint: four times the context means a quarter of the users. Long agent contexts are expensive.\n")

    title("Step 3: contiguous reservation vs paged blocks")
    rng = random.Random(1)
    lengths = [max(16, int(rng.lognormvariate(6.5, 0.8))) for _ in range(64)]
    w = kvcache.allocation_waste(lengths, reserved_max=4096, block_size=16)
    table([{"scheme": "reserve 4096 per request", "tokens_reserved": w["contiguous_tokens"],
            "wasted": f"{w['contiguous_waste']:.0%}"},
           {"scheme": "paged, 16-token blocks", "tokens_reserved": w["paged_tokens"], "wasted": f"{w['paged_waste']:.0%}"}],
          ["scheme", "tokens_reserved", "wasted"])
    print(f"64 requests hold {w['used_tokens']:,} real tokens. "
          "Paging wastes only the unused part of each last block, so far more requests fit.\n")


if __name__ == "__main__":
    main()
