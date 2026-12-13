"""Roofline estimates for one prefill and one decode step.

A step costs whichever is slower: moving bytes from HBM (memory time) or doing
the arithmetic (compute time). Real engines reach only part of the peak, so two
efficiency factors scale the peaks down:

- mbu: model bandwidth utilization, the share of peak HBM bandwidth achieved
- mfu: model FLOPs utilization, the share of peak tensor throughput achieved

The defaults (0.8 and 0.5) are common rules of thumb, not measurements.
Measure your own engine (lab 5) and put the real values in.
"""

from __future__ import annotations

from .hardware import GPU
from .models import Model

DEFAULT_MBU = 0.8
DEFAULT_MFU = 0.5


def _compute_dtype(weight_dtype: str) -> str:
    return "fp8" if weight_dtype in ("fp8", "int8", "int4", "fp4") else "bf16"


def step_time(model: Model, gpu: GPU, *, prefill_tokens: int = 0, decode_seqs: int = 0,
              decode_context: int = 0, prefill_context: int = 0, n_gpus: int = 1,
              weight_dtype: str = "bf16", kv_dtype: str = "bf16",
              mbu: float = DEFAULT_MBU, mfu: float = DEFAULT_MFU) -> dict:
    """Time for one engine step that runs `prefill_tokens` prompt tokens and one decode
    token for each of `decode_seqs` sequences whose average context is `decode_context`.

    The weights are read once per step whatever the batch size: that is why batching
    makes decode cheaper per token.
    """
    tokens = prefill_tokens + decode_seqs
    weight_bytes = model.weight_bytes(weight_dtype)
    kv_read = decode_seqs * decode_context * model.kv_bytes_per_token(kv_dtype)
    kv_write = tokens * model.kv_bytes_per_token(kv_dtype)
    bytes_moved = weight_bytes + kv_read + kv_write

    flops = tokens * model.flops_per_token()
    flops += decode_seqs * model.attn_flops_per_token(decode_context)
    # prompt tokens attend to the earlier prompt tokens: on average half the prompt
    flops += prefill_tokens * model.attn_flops_per_token(prefill_context + prefill_tokens // 2)

    bw = n_gpus * gpu.bw_bytes * mbu
    peak = n_gpus * gpu.peak_flops(_compute_dtype(weight_dtype)) * mfu
    mem_t = bytes_moved / bw
    comp_t = flops / peak if tokens else 0.0
    t = max(mem_t, comp_t)
    return {
        "seconds": t,
        "memory_s": mem_t,
        "compute_s": comp_t,
        "bound": "memory" if mem_t >= comp_t else "compute",
        "bytes": bytes_moved,
        "flops": flops,
        "intensity": flops / bytes_moved if bytes_moved else 0.0,
    }


def prefill(model: Model, gpu: GPU, prompt_tokens: int, **kw) -> dict:
    return step_time(model, gpu, prefill_tokens=prompt_tokens, **kw)


def decode(model: Model, gpu: GPU, batch: int, context: int, **kw) -> dict:
    r = step_time(model, gpu, decode_seqs=batch, decode_context=context, **kw)
    r["tokens_per_s_per_seq"] = 1.0 / r["seconds"]
    r["tokens_per_s_total"] = batch / r["seconds"]
    return r


def single_request(model: Model, gpu: GPU, prompt_tokens: int, output_tokens: int, **kw) -> dict:
    """TTFT and end-to-end time for one request alone on the GPU (batch of 1)."""
    pf = prefill(model, gpu, prompt_tokens, **kw)
    mid_context = prompt_tokens + output_tokens // 2
    dc = decode(model, gpu, 1, mid_context, **kw)
    ttft = pf["seconds"]   # the prefill pass ends with the logits of the first output token
    e2e = pf["seconds"] + (output_tokens - 1) * dc["seconds"]
    return {"ttft_s": ttft, "tpot_s": dc["seconds"], "e2e_s": e2e,
            "prefill_bound": pf["bound"], "decode_bound": dc["bound"],
            "prefill_intensity": pf["intensity"], "decode_intensity": dc["intensity"]}
